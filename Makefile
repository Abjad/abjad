.PHONY: black-check black-reformat build clean docs flake8 isort-check \
	isort-reformat mypy pytest pytest-coverage reformat release lint test
.PHONY: check-dist check-docs publish-dist publish-docs release-docs

black-check:
	black --check --diff .

black-reformat:
	black .

VERSION = $(shell python -c 'import tomllib; print(tomllib.load(open("pyproject.toml", "rb"))["project"]["version"])')
DIST = dist/abjad-$(VERSION)
ARTIFACTS = $(DIST).tar.gz $(DIST)-py3-none-any.whl
PAGES_REPO = https://github.com/Abjad/abjad.github.io.git
PAGES_BRANCH = master

build:
	test -n "$(VERSION)"
	rm -f $(DIST).sha256
	python -m build $(BUILD_FLAGS)
	twine check --strict $(ARTIFACTS)
	shasum -a 256 $(ARTIFACTS) > $(DIST).sha256

check-dist:
	shasum -a 256 $(ARTIFACTS) | diff - $(DIST).sha256
	twine check --strict $(ARTIFACTS)

publish-dist: check-dist
	twine upload $(ARTIFACTS)

clean:
	find . -name '*.pyc' -delete
	rm -rf __pycache__ .cache .tox build dist htmlcov prof source/*.egg-info

docs:
	make -C docs/ html

flake_ignore = --ignore=E203,E266,E501,W503
flake_options = --isolated --max-line-length=88

flake8:
	flake8 ${flake_ignore} ${flake_options}

release-docs:
	$(MAKE) -C docs clean
	$(MAKE) -C docs html SPHINXOPTS="-W $(SPHINXOPTS)"
	$(MAKE) check-docs

check-docs:
	test -s docs/build/html/index.html
	test -s docs/build/html/objects.inv
	head -n 3 docs/build/html/objects.inv | grep -Fxq "# Version: $(VERSION)"

publish-docs: check-docs
	@set -eu; \
	site=$$(mktemp -d); \
	trap 'rm -rf "$$site"' EXIT; \
	git clone --single-branch --branch "$(PAGES_BRANCH)" "$(PAGES_REPO)" "$$site"; \
	rsync -r --delete --exclude=.git --exclude=/CNAME docs/build/html/ "$$site/"; \
	touch "$$site/.nojekyll"; \
	git -C "$$site" add --all; \
	if ! git -C "$$site" diff --cached --quiet; then \
		git -C "$$site" commit -m "Update documentation for $(VERSION)"; \
		git -C "$$site" push origin "HEAD:refs/heads/$(PAGES_BRANCH)"; \
	fi

isort-check:
	isort --case-sensitive --check-only --diff --line-width=88 --multi-line=3 \
		--project=abjad --thirdparty=ply --thirdparty=roman --thirdparty=uqbar \
		--trailing-comma --use-parentheses .

isort-reformat:
	isort --case-sensitive --line-width=88 --multi-line=3 \
		--project=abjad --thirdparty=ply --thirdparty=roman --thirdparty=uqbar \
		--trailing-comma  --use-parentheses .

mypy:
	mypy source
	mypy tests

pytest:
	pytest source tests

pytest-coverage:
	pytest --cov-config=.coveragerc --cov-report=html --cov=abjad abjad tests \
		&& rm -rf htmlcov/

reformat: black-reformat isort-reformat

# Prepare locally. Publication always requires separate explicit targets.
release: build release-docs

lint: black-check flake8 isort-check mypy

test: lint pytest
