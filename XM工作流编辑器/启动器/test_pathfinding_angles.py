"""Compass-angle regressions use saved frames and never send real input."""
import importlib.util
import json
import math
from pathlib import Path
import sys
import traceback

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / '.xm_analysis/navigation_spin_frame'
PATCH = ROOT / 'XM工作流编辑器/启动器/pathfinding_turn.py'
EMBEDDED = globals().get('ANGLES_TEST_EMBEDDED', False)


def checks():
    if not EMBEDDED:
        sys.path.insert(0, str(ROOT / 'XM源码'))
    import cv2
    import numpy as np
    from mainapp.zujian import pathfinder_core as core
    from mainapp.zujian import pathfinder_playback as pb

    spec = importlib.util.spec_from_file_location('af_pathfinding_angles_patch', PATCH)
    patch = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(patch)
    if EMBEDDED:
        patch.install_engine()

    measurements = []
    completed = []

    def assert_heading(heading, expected, label, tolerance=3.0):
        assert heading is not None, label
        actual = math.degrees(heading) % 360.0
        error = abs((actual - expected + 180.0) % 360.0 - 180.0)
        assert error <= tolerance, (label, expected, actual, error)
        measurements.append({'case': label, 'expected_deg': expected,
                             'actual_deg': round(actual, 3)})

    def frame_from(template, mask, clockwise_delta):
        # OpenCV rotates counterclockwise; the fixture heading is clockwise.
        h, w = template.shape
        transform = cv2.getRotationMatrix2D((w / 2.0, h / 2.0),
                                           -clockwise_delta, 1.0)
        pixels = cv2.warpAffine(template, transform, (w, h),
                                flags=cv2.INTER_LINEAR,
                                borderMode=cv2.BORDER_REPLICATE)
        support = cv2.warpAffine(mask, transform, (w, h),
                                 flags=cv2.INTER_NEAREST,
                                 borderMode=cv2.BORDER_CONSTANT)
        contrast = 80.0 / max(1e-6, float(np.abs(pixels).max()))
        pixels = np.where(support > 0.5, 128.0 + pixels * contrast, 128.0)
        frame = np.full((100, 100), 128, np.uint8)
        x, y = (100 - w) // 2, (100 - h) // 2
        frame[y:y + h, x:x + w] = np.clip(pixels, 0, 255).astype(np.uint8)
        return cv2.cvtColor(frame, cv2.COLOR_GRAY2BGR)

    for shape, polygon in (
            ((31, 37), [(6, 4), (30, 8), (24, 25), (12, 22), (4, 13)]),
            ((43, 29), [(5, 5), (22, 9), (23, 19), (15, 20), (18, 36), (7, 32)])):
        yy, xx = np.indices(shape)
        mask = np.zeros(shape, np.uint8)
        cv2.fillPoly(mask, [np.asarray(polygon, np.int32)], 255)
        gray = np.where(mask, (xx * 11 + yy * 7 + (xx * yy % 13) * 9) % 190 + 30,
                        0).astype(np.uint8)
        h, w = shape
        for labels in ((17, 203), (11, 97, 188, 281)):
            anchors = []
            for compass in labels:
                transform = cv2.getRotationMatrix2D((w / 2.0, h / 2.0),
                                                   -float(compass), 1.0)
                pixels = cv2.warpAffine(gray, transform, (w, h),
                                        flags=cv2.INTER_LINEAR)
                support = cv2.warpAffine(mask, transform, (w, h),
                                         flags=cv2.INTER_NEAREST)
                anchors.append((compass, pixels, support))
            generic = core.IconNCC(gray, mask, anchors=anchors)
            assert generic.ok and len(generic._anchors) == len(labels)
            for expected in (*labels, labels[0] + 23, labels[1] - 19,
                             179, -179, 355):
                base = min(generic._anchors, key=lambda item: abs(
                    (expected - item[0] + 180.0) % 360.0 - 180.0))
                delta = (expected - base[0] + 180.0) % 360.0 - 180.0
                template, support, residual = generic._anchor_for(-expected)
                assert template is base[1] and support is base[2], (labels, expected)
                assert abs(residual + delta) < 1e-9, (labels, expected, residual, delta)
                frame = frame_from(base[1], base[2], delta)
                hit = generic.locate(frame, prior_xy=(50, 50), radius_px=5)
                assert hit is not None, (shape, labels, expected)
                assert_heading(hit[2], expected,
                               'generic_%dx%d_%danchors_%d' %
                               (h, w, len(labels), expected))
        single = core.IconNCC(gray, mask)
        assert single.ok and not single._anchors
        for expected in (0, 30, 90, 179, -179, -90, -30):
            frame = frame_from(single.templ, single.mask, expected)
            hit = single.locate(frame, prior_xy=(50, 50), radius_px=5)
            assert hit is not None, (shape, expected)
            assert_heading(hit[2], expected, 'generic_%dx%d_single_%d' %
                           (h, w, expected))
    completed.extend(['independent asymmetric templates in two sizes and shapes',
                      'two and four arbitrary compass anchors plus residual rotations',
                      'positive and negative headings across the 180-degree boundary',
                      'generic single-template rotation convention preserved'])

    required = ['inputs.json', 'icon.png', 'minimap.png'] + [
        'icon_%d.png' % deg for deg in (0, 90, 180, 270)]
    if not all((FIXTURE / name).is_file() for name in required):
        return {'checks': completed, 'measurements': measurements,
                'skipped': ['saved field regression: local capture files unavailable']}

    st = json.loads((FIXTURE / 'inputs.json').read_text(encoding='utf-8'))['settings']
    quads = [(deg, (FIXTURE / ('icon_%d.png' % deg)).read_bytes())
             for deg in (0, 90, 180, 270)]
    icon = (FIXTURE / 'icon.png').read_bytes()
    matcher = core.make_icon_matcher(icon, settings=st, quads=quads)
    assert isinstance(matcher, core.IconNCC) and matcher.ok
    assert len(matcher._anchors) == 4
    for expected in (0, 30, 90, 120, 180, 210, 270, 300):
        base_deg, template, mask = min(
            matcher._anchors,
            key=lambda item: abs((expected - item[0] + 180.0) % 360.0 - 180.0))
        delta = (expected - base_deg + 180.0) % 360.0 - 180.0
        frame = frame_from(template, mask, delta)
        hit = matcher.locate(frame, prior_xy=(50, 50), radius_px=5)
        assert hit is not None, ('anchors', expected)
        assert_heading(hit[2], expected, 'field_anchors_%d' % expected)

    single = core.make_icon_matcher(icon, settings=st)
    assert isinstance(single, core.IconNCC) and single.ok and not single._anchors
    for expected in (0, 30, 90, 120, 180, 210, 270, 300):
        frame = frame_from(single.templ, single.mask, expected)
        hit = single.locate(frame, prior_xy=(50, 50), radius_px=5)
        assert hit is not None, ('single', expected)
        assert_heading(hit[2], expected, 'field_single_%d' % expected)

    live = cv2.imdecode(np.frombuffer((FIXTURE / 'minimap.png').read_bytes(),
                                     np.uint8), cv2.IMREAD_COLOR)
    hit = matcher.locate(live, prior_xy=(132, 132), radius_px=4)
    assert hit is not None and math.hypot(hit[0] - 132, hit[1] - 132) < 3.0
    assert_heading(hit[2], 90.0, 'saved_minimap_east')

    channel = pb.IconChannel.__new__(pb.IconChannel)
    channel.st, channel.ic, channel.heading = st, matcher, None
    channel._tpl_bgr, channel._tpl_mask = core.decode_icon_template_color(icon)
    channel._tpl_mean = None
    heading, source = channel._heading_near(live, 132, 132)
    assert source == '模板', source
    assert_heading(heading, 90.0, 'local_heading_near_east')

    patch.install_engine()
    installed = core.IconNCC._anchor_for
    patch.install_engine()
    assert core.IconNCC._anchor_for is installed
    patched = core.make_icon_matcher(icon, settings=st, quads=quads)
    assert_heading(patched.locate(live, prior_xy=(132, 132), radius_px=4)[2],
                   90.0, 'installed_patch_east')
    completed.extend(['field regression: four anchors and four intermediate angles',
                      'field regression: single-template compass convention preserved',
                      'field regression: east-facing minimap and local heading extraction',
                      'runtime patch agrees and installs idempotently'])
    return {'checks': completed,
            'measurements': measurements}


try:
    result = {'ok': True, **checks()}
except BaseException:
    result = {'ok': False, 'error': traceback.format_exc()}
target = ROOT / ('.xm_analysis/pathfinding_angles_' +
                 ('embedded' if EMBEDDED else 'source') + '_tests.json')
target.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(result, ensure_ascii=False, indent=2))
if not result['ok']:
    raise AssertionError(result['error'])
