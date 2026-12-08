.PHONY: test check iso install-user
test:
	python3 -m unittest discover -s tests -v
check: test
	@for f in install.sh profiles/lite.sh build/*.sh; do bash -n $$f && echo "ok $$f"; done
iso:
	sudo ./build/build-iso.sh
install-user:
	./install.sh --user
