"""Required offline suites, shared with the host evidence reporter."""
LIFECYCLE = "offline_lifecycle"
FAULTS = "offline_faults"
INTERRUPTIONS = "offline_interruptions"

COVERAGE = {"off", "shooting", "menu", "stock", "offline", "refused", "saved",
            "full", "read-only", "corrupt", "missing"}
DEFAULT = 32
STRESS = 4096
LIMIT = 48


# Only these complete, public messages may cross into quiet host evidence.
DISCONNECT_FINDINGS = {
    "irreversible-assurance": "unknown outcome conflicts with 'Nothing irreversible was done'.",
    "restart-before-verification": "help recommends restarting before verification.",
}


def disconnect_finding(update: int, code: str) -> str:
    return f"Finding #40, disconnect after update {update}: {DISCONNECT_FINDINGS[code]}"


# Pin audited identities so adding another case cannot hide a lost check.
REQUIRED_LIFECYCLE = (
    "offline_faults.SeededFaults.test_campaign",
    "offline_faults.SeededFaults.test_lost_save_regression",
    "offline_lifecycle.Lifecycle.test_invalid_actions_leave_power_and_storage_unchanged",
    "offline_lifecycle.Lifecycle.test_only_saved_theme_survives_restart",
    "offline_lifecycle.Lifecycle.test_storage_failures_and_replacement",
    "offline_lifecycle.Lifecycle.test_card_removal_changes_interface_only",
    "offline_lifecycle.Lifecycle.test_unknown_preparation_survives_restart_without_retry",
    "offline_lifecycle.Lifecycle.test_invalid_fixtures_cannot_imply_a_valid_boot",
    "offline_lifecycle.Lifecycle.test_missing_profile_refuses_before_start",
    "offline_lifecycle.Lifecycle.test_incomplete_or_conflicting_evidence_refuses_replay",
    "offline_lifecycle.Lifecycle.test_gx85_identity_survives_restart_without_authorizing_installation",
)
REQUIRED_INSTALLER = (
    "test_flow.TestDryRun.test_dry_run_v13_uses_builtin_ram_key_and_v13_card_name",
    "test_flow.TestDryRun.test_dry_run_from_keyed_does_only_the_loader_update",
    "test_flow.TestDryRun.test_remaining_routes",
    "test_flow.TestRealFlowSimulated.test_full_install_v12_and_v13",
    "test_flow.TestRealFlowSimulated.test_already_installed_is_never_flashed_again",
    "test_flow.TestRealFlowSimulated.test_wrong_confirmation_word_writes_nothing",
    "test_flow.TestRealFlowSimulated.test_low_battery_stops_before_any_write",
    "test_flow.TestRealFlowSimulated.test_refused_camera_says_why_and_changes_nothing",
    "test_flow.TestRealFlowSimulated.test_unplugged_cable_mid_way_retries",
    "test_flow.TestRealFlowSimulated.test_camera_never_found_gives_up_cleanly",
    "test_flow.TestRealFlowSimulated.test_failed_ram_key_stops_before_the_update",
    "test_flow.TestRealFlowSimulated.test_unexpected_update_result_stops",
    "test_flow.TestRealFlowSimulated.test_camera_not_offering_update_stops_safely",
    "test_flow.TestRealFlowSimulated.test_closed_window_then_resume",
    "test_flow.TestRealFlowSimulated.test_region_step_reported_never_automated",
    "test_flow.TestRealFlowSimulated.test_verify_reports_restriction",
    "test_flow.TestLock.test_second_window_blocked",
    "test_flow.TestLock.test_stale_lock_from_closed_window_taken_over",
    "test_flow.TestCardPick.test_a_single_card_is_still_chosen_by_the_user",
    "test_flow.TestCardPick.test_the_chosen_entry_is_the_one_returned",
    "test_flow.TestCardPick.test_refresh_reads_the_list_again",
    "test_flow.TestCardPick.test_nothing_suitable_shows_the_missing_card_screen",
    "test_flow.TestLoaderRepair.test_a_failed_loader_test_after_update_2_is_repaired_not_fatal",
    "test_flow.TestLoaderRepair.test_an_installed_camera_with_a_broken_loader_is_repaired",
    "test_flow.TestLoaderRepair.test_an_installed_camera_that_is_fine_only_gets_the_final_card_step",
    "test_flow.TestLoaderRepair.test_when_the_repair_does_not_help_the_installation_stops_with_a_reason",
    "test_flow.TestUninstall.test_removing_on_a_stock_camera_is_a_no_op",
    "test_flow.TestUninstall.test_an_unusable_camera_is_refused",
    "test_flow.TestUninstall.test_run_wizard_dispatches_on_mode",
    "test_flow.TestMissingPackage.test_missing_package_on_a_computer_that_cannot_build",
    "test_engine.TestEngineProtocol.test_stdout_is_only_protocol",
    "test_engine.TestEngineProtocol.test_full_installation_in_demo",
    "test_engine.TestEngineProtocol.test_stages_advance_in_order",
    "test_engine.TestEngineProtocol.test_screens_are_structured",
    "test_engine.TestEngineProtocol.test_update_confirmation_needs_a_tick",
    "test_engine.TestEngineProtocol.test_the_card_is_always_chosen_from_a_list",
    "test_engine.TestEngineProtocol.test_camera_facts_are_reported",
    "test_engine.TestEngineEncoding.test_output_is_utf8_even_with_a_legacy_console_encoding",
    "test_engine.TestEngineUninstall.test_uninstall_runs_to_stock",
    "test_engine.TestEngineUninstall.test_uninstall_on_a_stock_camera_changes_nothing",
    "test_engine.TestEngineUninstall.test_the_first_screen_offers_install_or_remove",
    "test_engine.TestEngineStops.test_declining_the_risk_screen_stops_cleanly",
    "test_engine.TestEngineStops.test_low_battery_refuses_before_update",
    "test_engine.TestEngineStops.test_cancel_stops_at_the_next_question",
    "test_engine.TestEngineStops.test_declining_the_update_confirmation_writes_nothing",
    "offline_interruptions.Interruptions.test_power_loss",
    "offline_interruptions.Interruptions.test_cancel_before_update",
    "offline_interruptions.Interruptions.test_progress_storage_failure_after_verified_update",
    "offline_interruptions.Interruptions.test_disconnect_after_user_report",
    "offline_interruptions.Interruptions.test_failed_verification",
)
OPTIONAL_INSTALLER = {
    "test_flow.TestDryRun.test_dry_run_both_versions_write_nothing",
    "test_flow.TestEndToEndReplay.test_replayed_install_both_versions",
    "test_flow.TestQuickBackup.test_falls_back_to_the_slow_copy_when_the_read_fails",
    "test_flow.TestQuickBackup.test_falls_back_when_the_data_is_not_a_calibration",
    "test_flow.TestQuickBackup.test_quick_copy_matches_the_word_by_word_copy",
    "test_flow.TestQuickBackup.test_v13_uses_the_same_address_and_is_guarded_by_the_identity_check",
    "test_flow.TestRamKeyBuiltin.test_already_custom_writes_nothing",
    "test_flow.TestRamKeyBuiltin.test_official_block_patched_and_verified",
    "test_flow.TestRamKeyBuiltin.test_unexpected_block_writes_nothing",
    "test_flow.TestUninstall.test_removes_nova_from_an_installed_camera",
}

# Preserve the audit order (flow before engine). Discovery still runs new cases.
AUDITED_CASES: dict[str, set[str]] = {}
for name in (*REQUIRED_LIFECYCLE, *REQUIRED_INSTALLER, *OPTIONAL_INSTALLER):
    module = name.split(".", 1)[0]
    cases = AUDITED_CASES.setdefault(module, set())
    if name in cases:
        raise ValueError(f"Duplicate offline case: {name}")
    cases.add(name)

INSTALLER_MODULES = tuple(module for module in AUDITED_CASES if module not in (LIFECYCLE, FAULTS))
OFFLINE_MODULES = (LIFECYCLE, FAULTS, *INSTALLER_MODULES)
# make check-offline also runs the launcher tests in a separate process.
OFFLINE_SUMMARIES = 1 + len(OFFLINE_MODULES)

LAUNCHER_TESTS = 21
# The separate host installer subset may lack these proprietary or release fixtures.
OPTIONAL_HOST = set("""
test_card_platform.TestCardLayouts.test_final_with_nova_release
test_card_platform.TestNovaReleaseVersion.test_shipped_release_is_a_dispatcher_release
test_cli.TestCLI.test_install_dry_run_both_versions
test_cli.TestCLI.test_selftest_command
test_core.TestTargetData.test_recipe_v12_matches_flashed_report
test_core.TestV13LoaderStub.test_hook_site_and_free_area_in_v13_image
test_core.TestV13LoaderStub.test_package_diff_is_exactly_the_intended_bytes
test_core.TestV13LoaderStub.test_analysis_found_no_problem
test_core.TestPackages.test_all_packages_verify
test_core.TestPackages.test_installed_v12_package_is_the_owners
test_core.TestPackages.test_corruption_detected
test_core.TestPackages.test_foreign_signature_rejected
test_core.TestOfficialFile.test_official_zip_accepted
test_core.TestKeyGuard.test_project_key_matches_camera
test_core.TestRebuildSelfTest.test_rebuild_is_bit_identical_both_versions
test_core.TestReplayOwnerCamera.test_owner_camera_v12_stock
test_core.TestReplayOwnerCamera.test_installed_both_versions
test_core.TestReplayOwnerCamera.test_v13_stock_synthetic
test_core.TestReplayOwnerCamera.test_retail_pal_reported_restricted
test_core.TestReplayOwnerCamera.test_unknown_version_reads_nothing_else
""".split())
