PYTHON := /usr/bin/python3
VERSION := $(shell awk '/^Version:/ {print $$2}' packaging/deb/DEBIAN/control)
.PHONY: run test deb

run:
	$(PYTHON) -B src/zedykeys/main.py

test:
	@set -e; export QT_QPA_PLATFORM=offscreen PYTHONPATH="$(CURDIR)/src/zedykeys" OMP_NUM_THREADS=1; \
	for suite in tests/*.py; do echo "$$suite"; $(PYTHON) -B "$$suite"; done

deb:
	@set -eu; mkdir -p dist; stage=$$(mktemp -d); trap 'rm -rf "$$stage"' EXIT; \
	cp -R packaging/deb/. "$$stage/"; chmod 755 "$$stage" "$$stage/usr/bin/zedykeys"; \
	mkdir -p "$$stage/usr/share/zedykeys"; cp -R src/pixmaps "$$stage/usr/share/"; \
	cp src/zedykeys/*.py src/zedykeys/*.txt src/zedykeys/patterns.json "$$stage/usr/share/zedykeys/"; \
	dpkg-deb --root-owner-group -Zxz -b "$$stage" "dist/ZedyKeys-$(VERSION).deb"
