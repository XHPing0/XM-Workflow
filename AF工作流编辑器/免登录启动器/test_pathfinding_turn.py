"""Regression checks use fresh controllers and never send real input."""
import importlib.util
import json
import math
from pathlib import Path
import sys
import tempfile
import traceback
from types import SimpleNamespace

ROOT = Path('D:/game/AF_workFlow')
PATCH = ROOT / 'AF工作流编辑器/免登录启动器/pathfinding_turn.py'
EMBEDDED = globals().get('TURN_TEST_EMBEDDED', False)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def checks():
    if not EMBEDDED:
        sys.path.insert(0, str(ROOT / 'AF免登录源码'))
    from mainapp.zujian import pathfinder_playback as pb
    patch = load('af_pathfinding_turn_test', PATCH)
    results = []
    if not EMBEDDED:
        native = pb.PathFollower(pb.make_settings())
        native.identify(math.radians(10), .1, 0, 0, 20, math.radians(120))
        assert math.isclose(native.deg_per_px, .35)
        results.append('recovered source works before runtime patch')
    if EMBEDDED:
        original = pb.PathFollower(pb.make_settings())
        original.identify(math.radians(10), .1, 0, 0, 20, math.radians(30))
        assert original.deg_per_px == .3, 'Expected unpatched shipped engine'
        results.append('shipped defect reproduced')
    patch.install_engine()
    installed = pb.PathFollower.identify
    patch.install_engine()
    assert pb.PathFollower.identify is installed
    results.append('installation is idempotent')

    for invert, actual, dx in ((False, 10, 20), (False, -10, -20),
                               (True, -10, 20), (True, 10, -20)):
        follower = pb.PathFollower(pb.make_settings({'turn_invert': invert}))
        follower.identify(math.radians(actual), .1, 0, 0, dx, math.radians(120))
        assert math.isclose(follower.deg_per_px, .35), follower.deg_per_px
        assert follower.drift_rate == 0
    results.append('measured degrees, left/right and inverted steering')

    for actual, dt, dx in ((-10, .1, 20), (0, .1, 20), (10, 0, 20),
                           (float('nan'), .1, 20), (10, float('inf'), 20),
                           (10, .1, float('nan')), (90, .1, 1), (.001, .1, 20)):
        follower = pb.PathFollower(pb.make_settings())
        follower.identify(math.radians(actual), dt, 0, 0, dx, 0)
        assert follower.deg_per_px == .3, (actual, dt, dx, follower.deg_per_px)
    results.append('wrong direction, no response, bad intervals and outliers rejected')
    follower = pb.PathFollower(pb.make_settings())
    follower.identify(None, .1, 0, 0, 20, 0)
    assert follower.deg_per_px == .3

    follower = pb.PathFollower(pb.make_settings({'turn_mode': 'mouse'}))
    follower.set_path([[0, 0], [0, -100]])
    follower.step(0, 0, math.radians(90), 0, .1)
    pressed, signed, dx, desired = follower.take_press_stats()
    assert dx < 0 and pressed == signed == 0
    engine = type('TurnSample', (), {})()
    engine.follower = follower
    engine._prev_heading = math.radians(90)
    engine.heading = engine._prev_heading + math.radians(dx * .6)
    follower._mouse_acc = dx
    follower._mouse_deg_acc = desired
    pb.PlaybackEngine._identify_turn(engine, 1, .1)
    assert math.isclose(follower.deg_per_px, .375), follower.deg_per_px
    assert follower.take_press_stats() == (0, 0, 0, 0)
    for _ in range(30):
        follower.identify(math.radians(12), .1, 0, 0, 20, math.radians(150))
    assert abs(follower.deg_per_px - .6) < .001
    results.append('follower output through engine feedback converges to actual sensitivity')

    follower = pb.PathFollower(pb.make_settings())
    follower.identify(math.radians(60), .5, .5, .5, 0, 0)
    assert math.isclose(math.degrees(follower.turn_rate), 165)
    follower.identify(math.radians(-60), .5, .5, .5, 0, 0)
    assert math.isclose(math.degrees(follower.turn_rate), 165)
    follower.identify(.1, .1, 0, 0, 0, 0)
    assert math.isclose(follower.drift_rate, .1)
    results.append('keyboard calibration, direction guard and idle drift preserved')
    results.extend(feedback_checks(pb, patch))
    results.append(simulation_checks(pb))

    time_module = load('af_turn_packaging_test', PATCH.with_name('time_parameters.py'))
    with tempfile.TemporaryDirectory(prefix='pathfinding_turn_', dir=ROOT / '.af_analysis') as directory:
        stage = Path(directory)
        (stage / 'player_main.py').write_text(
            'from __future__ import annotations\n\ndef main():\n    return 0\n', encoding='utf-8')
        time_module.stage_player(stage)
        time_module.stage_player(stage)
        source = (stage / 'player_main.py').read_text(encoding='utf-8')
        assert source.count('# AF pathfinding turn bootstrap') == 1
        assert source.count('# AF time parameters bootstrap') == 1
        compile(source, str(stage / 'player_main.py'), 'exec')
        for filename in ('time_parameters.py', 'pathfinding_turn.py'):
            assert (stage / 'mainapp/script_engine' / filename).read_bytes() == PATCH.with_name(filename).read_bytes()
    for filename in ('time_parameters.py', 'pathfinding_turn.py'):
        assert (ROOT / 'AF免登录源码/mainapp/script_engine' / filename).read_bytes() == PATCH.with_name(filename).read_bytes()
    results.append('packaged player bootstrap, repeat staging and source copies')
    return results


def feedback_checks(pb, patch):
    st = pb.make_settings({'turn_mode': 'mouse', 'stuck_enable': False})
    engine = pb.PlaybackEngine(None, settings=st)
    engine.pos_map = (0, 0)
    engine.goal_map = (0, -100)
    engine.follower.set_path([[0, 0], [0, -100]])
    engine.state = pb.STATE_RUNNING
    engine.last_fix = {'score': 1}
    engine.icon = pb.IconChannel(None, st)
    mode = ['heading']

    def observation(frame, t):
        if mode[0] == 'missing':
            return None
        engine.icon._smooth_heading(math.pi / 2 if mode[0] == 'heading' else None, t)
        engine.icon.last_hit_t = t
        return {'xy': (130, 130), 'heading': engine.icon.heading, 'score': 1}

    engine.icon.update = observation
    engine._step_locate = lambda frame, t: setattr(engine, '_last_fix_t', t)
    engine.tick(object(), now=1)
    assert engine.sink.history[-1]['mouse'][0] < 0
    stats = (engine.follower._mouse_acc, engine.follower._mouse_deg_acc)
    for t in (1.03, 1.06, 1.09):
        engine.tick(None, now=t)
        assert engine.sink.history[-1]['mouse'] == (0, 0)
        assert (engine.follower._mouse_acc, engine.follower._mouse_deg_acc) == stats
    engine.tick(object(), now=1.2)
    assert engine.sink.history[-1]['mouse'][0] < 0, 'Identical new heading must still allow steering'
    mode[0] = 'position-only'
    engine.tick(object(), now=1.3)
    assert engine.sink.history[-1]['mouse'] == (0, 0)
    mode[0] = 'missing'
    engine.tick(object(), now=1.4)
    assert engine.sink.history[-1]['mouse'] == (0, 0)
    engine.tick(None, now=2.6)
    assert engine.coasting and engine.sink.history[-1]['mouse'] == (0, 0)

    fresh = SimpleNamespace(heading_src='motion', st=st, _last_fix_t=3, icon=None)
    assert patch.mouse_feedback_ready(fresh, 3, True)
    assert not patch.mouse_feedback_ready(fresh, 3.1, True)
    assert not patch.mouse_feedback_ready(fresh, 3, False)
    fresh.heading_src = 'icon'
    fresh.st = dict(st, map_rotates=True)
    assert patch.mouse_feedback_ready(fresh, 3, True)

    channel = pb.IconChannel(None, st)
    channel.ok = True
    channel.ic = SimpleNamespace(locate=lambda *args, **kwargs: (50, 50, .5, .85))
    channel.heading = 0
    channel.xy = channel._last_good_xy = (10, 10)
    channel._good_score = .9
    channel.last_hit_t = .5
    channel._yolo_hit = lambda frame: None
    channel._color_ok = lambda *args, **kwargs: True
    channel._full_search = lambda frame: None
    for t in (1, 1.1, 1.2):
        assert channel.update(pb.np.zeros((80, 80, 3), pb.np.uint8), t) is None
        assert channel.last_hit_t == .5
    assert channel.hold_used == 3 and channel.heading is None and channel.xy is None
    assert channel.lost_seconds(3) >= 2
    assert channel._hold_if_unproven((11, 11, .1, .95)) == (11, 11, .1, .95)

    for mode in ('keys', '2d'):
        follower = pb.PathFollower(pb.make_settings(
            {'turn_mode': 'keys' if mode == 'keys' else 'mouse',
             'move_mode': '3d' if mode == 'keys' else '2d',
             'steer_2d': 'hold', 'screen_per_map': 1.5,
             'screen_per_map_auto': False, 'view_w': 1000, 'view_h': 800}))
        follower.set_path([[0, 0], [0, -100]])
        before = follower.step(0, 0, math.pi / 2, 0, .1, now=1)
        follower._mouse_feedback_fresh = False
        after = follower.step(0, 0, math.pi / 2, 0, .1, now=2)
        if mode == 'keys':
            assert before['left'] and after['left']
        else:
            assert before['pointer_map'] is not None and after['pointer_map'] is not None
    return ['fresh feedback required through tick, missing frames, position-only and coasting',
            'motion and rotating-map feedback stays available',
            'rejected candidates cannot refresh position, heading or success time',
            'keyboard PWM and 2D pointing remain active without icon heading']


def simulation_checks(pb):
    for sample_gap in (1, 2, 5):
        for sensitivity in (.05, .3, 1.2):
            for invert in (False, True):
                st = pb.make_settings({'turn_mode': 'mouse', 'turn_invert': invert,
                    'mouse_deg_per_px': .3, 'icon_smooth': .22, 'stuck_enable': False})
                engine = pb.PlaybackEngine(None, settings=st)
                engine.pos_map, engine.goal_map = (0, 0), (0, -100)
                engine.follower.set_path([[0, 0], [0, -100]])
                engine.state = pb.STATE_RUNNING
                engine.last_fix = {'score': 1}
                engine.icon = pb.IconChannel(None, st)
                actual = [math.radians(120)]

                def observation(frame, t):
                    engine.icon._smooth_heading(actual[0], t)
                    engine.icon.last_hit_t = t
                    return {'xy': (50, 50), 'heading': engine.icon.heading, 'score': 1}

                engine.icon.update = observation
                engine._step_locate = lambda frame, t: setattr(engine, '_last_fix_t', t)
                for frame in range(400):
                    fresh = frame % sample_gap == 0
                    engine.tick(object() if fresh else None, now=1 + frame / 30)
                    dx = engine.sink.history[-1]['mouse'][0]
                    if not fresh:
                        assert dx == 0
                    actual[0] = pb.core.wrap_angle(actual[0] + math.radians(
                        dx * sensitivity * (-1 if invert else 1)))
                error = abs(math.degrees(actual[0]))
                assert error <= 3.5, (sample_gap, sensitivity, invert, error)
    return '18 closed-loop simulations across sensor rates, mouse sensitivities and inversion converge'


try:
    result = {'ok': True, 'checks': checks()}
except BaseException:
    result = {'ok': False, 'error': traceback.format_exc()}
target = ROOT / ('.af_analysis/pathfinding_turn_' + ('embedded' if EMBEDDED else 'source') + '_tests.json')
target.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(result, ensure_ascii=False, indent=2))
if not result['ok']:
    raise AssertionError(result['error'])
