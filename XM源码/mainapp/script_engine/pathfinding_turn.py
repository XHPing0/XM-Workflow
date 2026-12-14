"""Shared compass-angle conversion and mouse steering with fresh feedback."""
import math


def calibrate_mouse(follower, d_heading, dt, mouse_dx):
    from mainapp.zujian import pathfinder_playback as pb

    if not all(math.isfinite(v) for v in (d_heading, dt, mouse_dx)) or dt <= 1e-3:
        return
    direction = -mouse_dx if pb._b(follower.st, 'turn_invert') else mouse_dx
    if d_heading * direction <= 0:
        return
    # Heading is measured in radians; sensitivity is degrees per mouse pixel.
    per_px = abs(math.degrees(d_heading) / mouse_dx)
    if 0.002 <= per_px <= 20.0:
        follower.deg_per_px = pb.clamp(
            follower.deg_per_px + (per_px - follower.deg_per_px) * 0.25,
            0.005, 20.0)


def mouse_feedback_ready(engine, t, has_frame):
    from mainapp.zujian import pathfinder_playback as pb

    if not has_frame:
        return False
    if engine.heading_src == 'motion' or pb._b(engine.st, 'map_rotates'):
        return engine._last_fix_t == t
    icon = engine.icon
    return (icon is not None and icon._miss == 0
            and getattr(icon, '_mouse_heading_t', None) == t)


def install_engine():
    from mainapp.zujian import pathfinder_playback as pb
    from mainapp.zujian import pathfinder_core as core

    if getattr(pb, '_af_mouse_feedback', False):
        return
    # Preserve keyboard behavior when upgrading an already patched editor.
    original = getattr(pb.PathFollower.identify, '_af_original', pb.PathFollower.identify)

    def identify(self, d_heading, dt, pressed_t, signed_t, mouse_dx, mouse_dheading):
        try:
            if mouse_dx:
                calibrate_mouse(self, d_heading, dt, mouse_dx)
                return
            return original(self, d_heading, dt, pressed_t, signed_t, mouse_dx, mouse_dheading)
        except Exception:
            return

    identify._af_mouse_calibration = True
    identify._af_original = original
    pb.PathFollower.identify = identify

    original_anchor = core.IconNCC._anchor_for

    def anchor_for(self, deg):
        if not getattr(self, '_anchors', None):
            return original_anchor(self, deg)
        template, mask, residual = original_anchor(self, -float(deg))
        return template, mask, -residual

    # Restored sources already convert compass anchors to image rotation angles.
    if not getattr(core.IconNCC, '_af_compass_anchors', False):
        core.IconNCC._anchor_for = anchor_for
        core.IconNCC._af_compass_anchors = True

    original_hold = pb.IconChannel._hold_if_unproven

    def hold_if_unproven(self, hit, frame_bgr=None):
        before = self.hold_used
        result = original_hold(self, hit, frame_bgr)
        return None if self.hold_used != before else result

    pb.IconChannel._hold_if_unproven = hold_if_unproven
    original_smooth = pb.IconChannel._smooth_heading

    def smooth_heading(self, th, t):
        self._mouse_heading_t = t if th is not None else None
        return original_smooth(self, th, t)

    pb.IconChannel._smooth_heading = smooth_heading
    original_tick = pb.PlaybackEngine.tick
    original_step = pb.PathFollower.step

    def tick(self, frame_bgr=None, now=None):
        self.follower._af_feedback_engine = self
        self._af_feedback_has_frame = frame_bgr is not None
        return original_tick(self, frame_bgr, now=now)

    def step(self, *args, **kwargs):
        engine = getattr(self, '_af_feedback_engine', None)
        ready = (engine is None or mouse_feedback_ready(
            engine, engine.last_t, engine._af_feedback_has_frame))
        self._mouse_feedback_fresh = ready
        before = (self._mouse_acc, self._mouse_deg_acc)
        result = original_step(self, *args, **kwargs)
        if not ready and not self.mode2d and self.st.get('turn_mode') == 'mouse':
            result['mouse'] = (0, 0)
            self._mouse_acc, self._mouse_deg_acc = before
        return result

    pb.PlaybackEngine.tick = tick
    pb.PathFollower.step = step
    pb._af_mouse_feedback = True
