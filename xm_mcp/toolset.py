"""Versioned public names. Verify the real stdio registration, not just its size."""

VERSION = "3.3.2"

BASE_240 = frozenset("""
xm_ask_capability
xm_bind_window
xm_canvas_preview
xm_capture_window
xm_card
xm_catalog
xm_compare_frames
xm_create_workflow
xm_crop_template
xm_debug_control
xm_debug_workflow
xm_demo_to_workflow
xm_diagnose_workflow
xm_edit_canvas
xm_editor_status
xm_focus_canvas
xm_get_canvas
xm_list_templates
xm_list_windows
xm_list_workflows
xm_open_workflow
xm_optimize_node
xm_read_workflow
xm_record_demo
xm_release_window
xm_repair_workflow
xm_restore_workflow
xm_rule
xm_run_logs
xm_run_observed
xm_run_status
xm_run_workflow
xm_sample_colors
xm_save_canvas
xm_scenario
xm_simulate_workflow
xm_stop_workflow
xm_test_card
xm_tune_card
xm_undo_canvas
xm_update_workflow
xm_validate_workflow
xm_workflow_history
""".split())

PERFORMANCE_260 = {"xm_performance_status", "xm_performance_report", "xm_node_benchmark"}
RECORDING_280 = {"xm_recording_start", "xm_recording_stop", "xm_list_recordings"}
TIMELINE_290 = {"xm_get_timeline", "xm_get_recording_frame", "xm_export_clip"}
NARRATION_2100 = {"xm_get_transcript", "xm_get_action_context", "xm_extract_key_frames"}
SCENES_2110 = {"xm_list_scenes","xm_test_scene"}
CALLS_2120 = {"xm_list_subworkflows"}
TRIGGERS_2130 = {"xm_list_triggers"}
WATCHDOG_2140 = {"xm_watchdog_status","xm_list_incidents"}
INTEGRATION_300 = {"xm_run_overview"}
TOOL_NAMES = (INTEGRATION_300 | WATCHDOG_2140 | TRIGGERS_2130 | CALLS_2120 | SCENES_2110 |
              BASE_240 | PERFORMANCE_260 | RECORDING_280 | TIMELINE_290 | NARRATION_2100)
