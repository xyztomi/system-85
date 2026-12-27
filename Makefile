.DEFAULT_GOAL := check
.PHONY: check doctor finish simulator screenshot visual test test-display test-packaging test-release typecheck

check: test visual
	git diff --check HEAD

doctor:
	python3 tools/doctor.py

finish:
	python3 tools/doctor.py --finish

typecheck:
	uvx ty@1.5.0 check --extra-search-path installer tools/release tools/doctor.py

test-packaging:
	cd tools/release && python3 -m unittest

test-display:
	mkdir -p developer/out
	$(CC) -O2 -DDISP_HOST -Ideveloper/src -Wno-int-to-pointer-cast developer/src/disp.c developer/test/disp/handoff.c -o developer/out/handoff
	developer/out/handoff gui-first
	developer/out/handoff timeout
	developer/out/handoff busy
	developer/out/handoff suppressed

test: test-display test-packaging
	cd installer/tests && SYSTEM85_HOST_ONLY=1 python3 -m unittest test_card_platform test_cli test_core

test-release:
	cd installer/tests && python3 -m unittest test_card_platform.TestNovaReleaseVersion.test_shipped_release_is_a_dispatcher_release

simulator: developer/host/sim

SIM_SRC := host/sim.c host/nm_mock.c $(addprefix src/,gfx.c menu.c pages.c feat.c looks.c assets.c lut3d.c cube.c opengate.c ui.c can.c filmdb.c lutc.c g9menu.c s9menu.c i18n.c)
developer/host/sim: Makefile $(addprefix developer/,$(SIM_SRC)) $(wildcard developer/src/*.h developer/src/*.inc developer/host/*.inc)
	cd developer && $(CC) -O2 -DCUBE_HOST -o host/sim $(SIM_SRC)

screenshot: simulator
	python3 developer/host/screens.py

visual: simulator
	python3 developer/host/screens.py --check
