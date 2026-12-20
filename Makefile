# vim: ft=make ts=4 sw=4 noet
# Copyright © 2025,2026 Ralph Seichter

define usage

Available 'make' targets are:

all …………………… Build everything.
build ……………… Build distribution artifacts.
clean ……………… Cleanup workspace.
cov …………………… Coverage analysis.
docs ………………… Generate documentation.
fla …………………… Run flake8 checks.
fmt …………………… Format source code.
help ………………… Display this text.
lint ………………… Lint YAML files.
mrproper ……… Thoroughly cleanup workspace.
pdocs ……………… Publish documentation.
pypi ………………… Upload artifacts to PyPI.
setup ……………… Setup Python virtual environment.
setver …………… Set version number.
stamp ……………… Stamp with latest commit SHA.
test ………………… Run unit tests.

endef

pip		:= .venv/bin/pip
pyenv	:= PYTHONPATH=src
sedi	:= sed -E -i
ver		?=

.PHONY:	all build clean cov dbranch docs fla fmt help lint mrproper pdocs pypi setup setver stamp tagclean test

help:
	$(info $(usage))
	@exit 0

find_ := find . -regextype posix-extended
clean:
	$(find_) '(' -name dist -o -regex '.*\.(bak|log|tmp)' ')' -print0 | xargs -0r rm -rv

mrproper:	clean
	$(find_) '(' -name 'tmp*' -o -regex '.*/(egg-info|__pycache__)' ')' -print0 | xargs -0r rm -rv

setver:
	@if [[ -z "$(ver)" ]]; then echo Usage: make $@ ver="{semantic-version}"; exit 1; fi
	$(sedi) 's/^(version =).*/\1 "$(ver)"/i' pyproject.toml src/stown/*.py
	$(sedi) 's/^(:revnumber:).*/\1 $(ver)/' docs/stown.adoc

docs:
	$(pyenv) python >usage.tmp -m stown -h
	catto -r docs/usage.txt usage.tmp
	make -C docs

pdocs:	docs
	scripts/publish.sh docs

lint:
	yamllint .github/workflows/*.yml

fmt:
	isort src tests
	black src tests

fla:	fmt
	flake8 . --config=.flake8

rev ?= $(shell git rev-parse --short HEAD)
stamp:
	$(sedi) 's/^(COMMIT_SHA =).+/\1 "$(rev)"/' src/stown/*.py

build:	stamp fmt mrproper
	python -m build

all:	fla build docs

cov:	fmt lint
	$(pyenv) coverage run -m unittest discover -s tests
	coverage html
	coverage report -m

test:
	rm -fr tests/tmp tests/*.log
	$(pyenv) python -m unittest discover -s tests -f
#	$(pyenv) python -m unittest discover -s tests -f -k test_unlink_random -v

pypi:
	twine check dist/*
	twine upload dist/*

setup:
	@if [[ -e .venv ]]; then echo >&2 .venv already exists; exit 1; fi
	python -m venv .venv
	$(pip) install -U pip wheel
	$(pip) install -r requirements.txt

dbranch:
	@if [[ -z "$(b)" ]]; then echo Usage: make $@ b="{branch}"; exit 1; fi
	git remote | while read -r r; do git push -d "$$r" "$$b"; done
	git branch -d "$$b"

dtag:
	@if [[ -z "$(t)" ]]; then echo Usage: make $@ t="{tag}"; exit 1; fi
	git remote | while read -r r; do git push -d "$$r" "$$t"; done
	git tag -d "$$t"

tagclean:
	@if [[ -z "$(repo)" ]]; then echo Usage: make $@ repo="{git-remote-repository}"; exit 1; fi
	git ls-remote $(repo) --tags '0.*' | awk -F /tags/ '{print $$2}' | \
		xargs -r git push -d $(repo)
