.DEFAULT_GOAL := check
.PHONY: check-desktop visual-review verify-pages handbook check-docs test-films check-ui check-strings check-films docs-shots check check-arm test-sanitize visual-sanitize doctor finish simulator screenshot visual test test-display test-spring spring-sanitize test-packaging test-release typecheck

check-ui: check-strings check-films visual check-arm test-sanitize

check-films:
	python3 developer/gen/mkfilms.py --check

check-strings:
	python3 developer/gen/mkstrings.py --check

docs-shots:
	@test -n "$(SHOTS)" || { echo "Choose a screenshot filter, e.g. make docs-shots SHOTS=lut"; exit 2; }
	uv run --no-project --python 3.13 --with pillow==13.0.0 developer/host/readme_shots.py --both "$(SHOTS)"

handbook:
	uv run --no-project --python 3.13 --with zensical==0.1.8 tools/build_handbook.py

check-docs:
	python3 tools/check_docs.py

check: check-docs check-strings check-films test visual
	git diff --check HEAD

.PHONY: verify
verify:
	python3 -I tools/verify.py

.PHONY: compare-verification
compare-verification:
	python3 tools/compare_verification.py "$$PR" $(if $(LOCAL),--local "$$LOCAL")

doctor:
	python3 tools/doctor.py

finish:
	python3 tools/doctor.py --finish $(if $(or $(PR),$(REVIEWED)),--pr "$$PR" --reviewed "$$REVIEWED")

typecheck:
	@test -f developer/out/spring-deps/unicorn/__init__.py && test -f developer/out/spring-deps/elftools/elf/elffile.py || { echo "Missing spring dependencies. Run make setup-spring first."; exit 1; }
	uvx ty@1.5.0 check --extra-search-path developer/out/spring-deps --extra-search-path installer/tests tools/arm_spring.py tools/spring_config.py tools/test_spring_workflow.py
	uvx ty@1.5.0 check --extra-search-path installer --extra-search-path installer/tests --extra-search-path developer/gen developer/gen/font_paths.py tools/release tools/doctor.py tools/test_doctor.py tools/private_log.py tools/test_private_log.py tools/verify.py tools/ci_summary.py tools/compare_verification.py tools/check_safety_rules.py tools/test_safety_ci.py tools/test_verify.py tools/check_arm.py tools/test_arm.py tools/check_docs.py tools/build_handbook.py tools/test_check_docs.py tools/test_languages.py tools/verify_pages.py tools/test_verify_pages.py tools/offline.py tools/test_offline.py installer/tests/host_suite.py installer/tests/offline_config.py installer/tests/offline_suite.py installer/tests/offline_engine.py installer/tests/offline_interruptions.py installer/tests/virtual_camera.py installer/tests/offline_lifecycle.py installer/tests/offline_faults.py

test-packaging:
	cd tools/release && python3 -m unittest

DISPLAY_SRC := developer/src/disp.c developer/test/disp/handoff.c
DISPLAY_FLAGS := -DDISP_HOST -Ideveloper/src -Wno-int-to-pointer-cast
DISPLAY_CASES := gui-first before-timeout timeout busy suppressed
SANITIZERS := -O1 -g -fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer

test-display: developer/out/handoff
test-sanitize: developer/out/handoff-sanitized spring-sanitize visual-sanitize
test-display test-sanitize:
	@set -e; for scenario in $(DISPLAY_CASES); do $< "$$scenario"; done

developer/out/handoff-sanitized developer/out/spring-sanitized developer/out/sim-sanitized: HOST_FLAGS := $(SANITIZERS)
HOST_FLAGS := -O2

developer/out/handoff developer/out/handoff-sanitized: $(DISPLAY_SRC) developer/src/disp.h developer/src/hud.h developer/src/plat.h Makefile
	mkdir -p developer/out
	$(CC) $(HOST_FLAGS) $(DISPLAY_FLAGS) $(DISPLAY_SRC) -o $@

# Link the real spring without pulling in the renderer and its camera dependencies.
SPRING_LD := -Wl,$(if $(filter Darwin,$(shell uname -s)),-dead_strip,--gc-sections)
test-spring: developer/out/spring
	$<
spring-sanitize: developer/out/spring-sanitized
	$<

developer/out/spring developer/out/spring-sanitized: developer/test/ui/spring.c developer/src/ui.c $(wildcard developer/src/*.h) Makefile
	mkdir -p developer/out
	$(CC) $(HOST_FLAGS) -Ideveloper/src -ffunction-sections -fdata-sections $(filter %.c,$^) $(SPRING_LD) -o $@

.PHONY: check-offline check-lifecycle test-installer test-interruptions test-lifecycle check-arm-12 check-arm-13
test-installer:
	python3 -I tools/offline.py --installer

test-interruptions:
	python3 -I tools/offline.py --interruptions

check-lifecycle: typecheck
	$(MAKE) test-lifecycle

.PHONY: test-faults stress-faults
test-faults:
	python3 -I tools/offline.py --faults

stress-faults:
	python3 -I tools/offline.py --faults stress

test-lifecycle:
	python3 -I tools/offline.py --lifecycle

check-offline:
	python3 -I tools/test_offline.py
	python3 -I tools/offline.py

# Compile the shared tree only. The release relocation step needs private inputs.
check-arm:
	$(MAKE) -k check-arm-12 check-arm-13

check-arm-12 check-arm-13: check-arm-%:
	python3 -I tools/check_arm.py $*

.PHONY: test-arm-failure
test-arm-failure:
	cd tools && python3 -m unittest test_arm.ArmCompilerFailure

test: test-display test-spring test-packaging
	cd tools && python3 -m unittest test_arm.ArmBuild test_doctor test_private_log test_safety_ci test_verify test_check_docs test_languages test_verify_pages
	cd installer/tests && SYSTEM85_HOST_ONLY=1 python3 host_suite.py

test-release:
	cd installer/tests && python3 -m unittest test_card_platform.TestNovaReleaseVersion.test_shipped_release_is_a_dispatcher_release

simulator: developer/host/sim

SIM_SRC := host/sim.c host/nm_mock.c $(addprefix src/,gfx.c menu.c pages.c feat.c looks.c assets.c lut3d.c cube.c opengate.c ui.c can.c filmdb.c lutc.c g9menu.c s9menu.c i18n.c)
developer/host/sim developer/out/sim-sanitized: Makefile $(addprefix developer/,$(SIM_SRC)) $(wildcard developer/src/*.h developer/src/*.inc developer/host/*.inc)
	mkdir -p developer/out
	cd developer && $(CC) $(HOST_FLAGS) -DCUBE_HOST -o $(patsubst developer/%,%,$@) $(SIM_SRC)

test-films: simulator
	SANITIZED= python3 developer/host/interactions.py --films

visual-sanitize: developer/out/sim-sanitized
	python3 developer/host/screens.py --check --sanitized
	SANITIZED=1 python3 developer/host/interactions.py

screenshot: simulator
	python3 developer/host/screens.py

visual: simulator
	python3 developer/host/screens.py --check
	python3 developer/host/interactions.py

check-desktop:
	python3 tools/release/check_desktop.py

verify-pages: handbook
	python3 tools/verify_pages.py

visual-review: simulator
	uv run --no-project --python 3.13 --with pillow==13.0.0 developer/host/visual_review.py

.PHONY: setup-spring test-arm-spring test-spring-controls
setup-spring:
	python3 -I tools/spring_config.py

test-spring-controls:
	python3 -I tools/test_spring_workflow.py

test-arm-spring:
	python3 -I tools/offline.py --spring
