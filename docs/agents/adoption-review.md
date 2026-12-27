# GX85 and macOS adoption review

Reviewed against upstream main at a9cc1b0. Recheck changed heads before porting. This is a planning record. No PR was merged and no camera was connected.

## Standards

- [#33](https://github.com/frxncyyy/nova/pull/33) at 67b7c2a duplicates favourites in a 400-row list. With 340 LUTs and 60 stars even the controls and headers no longer fit. Preserve access to all packs as required by the menu design. Use a separate filtered view.
- [#29](https://github.com/frxncyyy/nova/pull/29) at 380543f adds a shelf in generated data without updating the generator. Regeneration drops its label. Keep generator output reproducible.
- No documented rules blocked the four smaller changes. Keep the installer and webcam launchers consistent.

## Spec and evidence

| Candidate | Decision and verification |
|---|---|
| [#59](https://github.com/frxncyyy/nova/pull/59) ae49eec | Port the packaging fix. All 27 release tests passed on arm64 macOS. Signing commands were simulated. Real app launch, notarization and Intel hardware remain unverified. |
| [#60](https://github.com/frxncyyy/nova/pull/60) ba74877 | Adapt the probe. A broken override can mask the bundled library. Preflight and transport can disagree when lookup fails. All 11 lookup tests passed. The platform suite had 49 passes, one skip and one missing release archive failure reproduced on main. |
| [#47](https://github.com/frxncyyy/nova/pull/47) fabf92a | Port the zero-buffer guard with a release interleaving regression. The wait is bounded. A still-busy GUI needs separate test coverage. Static review only. |
| [#44](https://github.com/frxncyyy/nova/pull/44) 43d32f6 | Port once. Six failures on main, all ten supplied jump cases passed on the candidate. Only 28,000 px was tested in both directions. Add reverse and mid-motion cases. |
| #29 and #33 | Use as design references. Both include the scrolling change. #29 reports removal on a rejected 49th star. #33 changes the save format. Avoid importing either branch wholesale. |

## Simulator baseline

From developer/ use the build in DEVELOPERS.md section 4. On Apple Silicon the link fails for c24_fix_extra, g9cs_current_crc, g9cs_file_crc, g9cs_restore, nova_card_events and nova_fs_ok. Start with the host mocks and check the screenshot scripts for independent source lists. A rendered frame proves host rendering only.
