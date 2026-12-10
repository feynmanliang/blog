HUGO ?= $(if $(wildcard .tools/bin/hugo),.tools/bin/hugo,hugo)
PYTHON ?= python3
BASE_URL ?= https://feynmanliang.com/

.PHONY: bootstrap build serve check check-site check-rendering check-search check-infra

bootstrap:
	$(PYTHON) scripts/install_hugo.py

build:
	$(HUGO) --gc --minify --panicOnWarning --printPathWarnings --cleanDestinationDir --baseURL "$(BASE_URL)"

serve:
	$(HUGO) server --buildDrafts --disableFastRender

check: build
	$(MAKE) check-site check-rendering check-search

check-site:
	$(PYTHON) scripts/check_site.py public --base-url "$(BASE_URL)"

check-rendering:
	$(PYTHON) scripts/check_rendering.py --hugo "$(HUGO)"

check-search:
	node --test tests/search.test.mjs

check-infra:
	tofu -chdir=infra fmt -check
	tofu -chdir=infra init -backend=false -input=false -lockfile=readonly
	tofu -chdir=infra validate
	tofu -chdir=infra test
