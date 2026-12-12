SCHEMA    := src/warp/schema/warp.yaml
EXT_SCHEMA := src/warp/schema/extensions/warp_full.yaml
TSCHEMA   := src/warp/schema/warp_templates.yaml
TEMPLATES := templates/node_templates.yaml
PY        ?= python
# Optional: path to dosdp-tools (https://github.com/INCATools/dosdp-tools/releases)
DOSDP_TOOLS ?= dosdp-tools

# Generators print to stdout; on Windows that is not UTF-8 unless told.
export PYTHONIOENCODING := utf-8
export PYTHONUTF8 := 1

# Core annotated statement sets (causal + interaction + critical appraisal).
STATEMENTS  := examples/bloodroot_statements.yaml \
               examples/kramer1995_statements.yaml \
               examples/murphy2005_appraisal.yaml
DERIVED     := $(STATEMENTS:.yaml=.derived.yaml)
ASSESSMENTS := examples/bloodroot_assessment.yaml examples/kramer1995_assessment.yaml

# Parked extension statement sets (strategies, recommendation, tolerance, cost,
# implementation, criteria). Built and tested via `make extensions`.
EXT_STATEMENTS := extensions/examples/recommendation_statements.yaml \
                  extensions/examples/strategy_statements.yaml \
                  extensions/examples/tolerance_statements.yaml \
                  extensions/examples/cost_statements.yaml \
                  extensions/examples/implementation_statements.yaml

# Appraisal schemes (docs/appraisal.md): generated from the tool's CSVs in
# vocab/appraisal/source/ by scripts/build_scheme.py, cited by appraisals.
SCHEMES     := vocab/appraisal/ceecat-0.3.yaml

# Enum values are OWL individuals unless an enum says otherwise with
# `implements:` (predicate enums say owl:ObjectProperty).
OWLGEN_FLAGS := --no-use-native-uris --xsd-anyuri-as-iri \
                --default-permissible-value-type owl:NamedIndividual

# Hand-maintained predicate declarations (D13) and the ROBOT catalog that
# resolves the logical layer's owl:imports to local files.
RELATIONS     := src/warp/owl/warp-relations.ttl
EXT_RELATIONS := src/warp/owl/extensions/warp-relations-full.ttl
CATALOG       := src/warp/owl/catalog-v001.xml
ROBOT         ?= robot

OWL_FILES = project/nodes.ttl project/axioms.ttl project/statements.ttl \
            project/warp.owl.ttl project/scales.ttl project/local_terms.ttl \
            project/appraisal_schemes.ttl \
            $(wildcard project/local_classes.ttl) \
            $(RELATIONS)

.PHONY: all templates patterns vocab nodes derive validate check lint gen rdf owl \
        owl-check reports profiles profile profile-check test extensions owl-dosdp clean

# Core WARP build: causal + interaction + appraisal
all: patterns vocab derive nodes gen rdf owl validate check owl-check reports \
     profiles profile-check test

# --- Node templates ----------------------------------------------------------

templates:
	linkml-validate -s $(TSCHEMA) -C NodeTemplateCollection $(TEMPLATES)

patterns: templates
	$(PY) scripts/gen_dosdp.py $(TEMPLATES) patterns
	for f in patterns/*.yaml; do \
	  [ $$f = patterns/prefixes.yaml ] || $(PY) -m dosdp validate -i $$f || exit 1; \
	done

vocab:
	$(PY) scripts/build_scheme.py vocab/appraisal/source --tool ceecat --version 0.3 \
	  --out vocab/appraisal/ceecat-0.3.yaml
	$(PY) scripts/gen_vocab.py vocab/scales.yaml --out project/scales.ttl \
	  --local vocab/local --local-out project/local_terms.ttl \
	  --classes-out project/local_classes.ttl \
	  --appraisal $(SCHEMES) --appraisal-out project/appraisal_schemes.ttl

nodes: templates derive
	$(PY) scripts/expand_nodes.py $(TEMPLATES) $(DERIVED) \
	  --owl project/nodes.ttl --tsv-dir patterns/data

owl-dosdp: patterns nodes
	mkdir -p project/dosdp
	for t in patterns/data/*.tsv; do \
	  p=$$(basename $$t .tsv); \
	  $(DOSDP_TOOLS) generate --obo-prefixes=true --prefixes=patterns/prefixes.yaml \
	    --template=patterns/$$p.yaml --infile=$$t --outfile=project/dosdp/$$p.ofn || exit 1; \
	done

# --- Statements (Core: 3 passes) ---------------------------------------------

derive:
	for f in $(STATEMENTS); do \
	  $(PY) scripts/derive_propositions.py $$f $${f%.yaml}.derived.yaml --names $(STATEMENTS) || exit 1; \
	done
	for d in $(DERIVED); do \
	  $(PY) scripts/derive_studies.py $$d $$d --names $(DERIVED) || exit 1; \
	done
	for d in $(DERIVED); do \
	  $(PY) scripts/derive_appraisals.py $$d $$d --schemes $(SCHEMES) --names $(DERIVED) || exit 1; \
	done

validate: derive gen rdf owl
	linkml-validate -s $(SCHEMA) -C StatementSet $(STATEMENTS) $(DERIVED) $(ASSESSMENTS) $(SCHEMES)
	$(PY) scripts/check_refs.py $(STATEMENTS) $(DERIVED) $(ASSESSMENTS) $(SCHEMES)
	$(PY) scripts/check_owl.py $(OWL_FILES)
	$(PY) scripts/build_scheme.py vocab/appraisal/source --tool ceecat --version 0.3 \
	  --out vocab/appraisal/ceecat-0.3.yaml --check
	$(PY) scripts/check_appraisals.py $(DERIVED) $(ASSESSMENTS) --schemes $(SCHEMES)

check: derive
	$(PY) scripts/report_terminology.py --check
	$(PY) scripts/check_statements.py $(DERIVED) $(ASSESSMENTS)
	$(PY) scripts/check_values.py $(STATEMENTS) $(DERIVED) $(ASSESSMENTS)
	$(PY) scripts/render_statements.py $(DERIVED) $(ASSESSMENTS) --check

lint:
	-linkml-lint $(SCHEMA)
	linkml-lint $(TSCHEMA)

gen:
	mkdir -p project
	gen-json-schema $(SCHEMA) > project/warp.schema.json
	gen-owl $(OWLGEN_FLAGS) $(SCHEMA) > project/warp.owl.raw.ttl
	$(PY) scripts/clean_owl.py project/warp.owl.raw.ttl project/warp.owl.ttl \
	  --relations $(RELATIONS)
	rm -f project/warp.owl.raw.ttl

# --- RDF and OWL -------------------------------------------------------------

rdf: derive
	$(PY) scripts/export_rdf.py $(DERIVED) $(ASSESSMENTS) $(SCHEMES) --out project/statements.ttl

owl: derive
	$(PY) scripts/project_owl.py $(DERIVED) $(ASSESSMENTS) --out project/axioms.ttl \
	  --report project/reports/projection.md

owl-check:
	$(PY) scripts/check_profiles.py --robot "$(ROBOT)"

# --- Reports -----------------------------------------------------------------

reports: derive
	$(PY) scripts/render_statements.py $(DERIVED) $(ASSESSMENTS) \
	  --out project/reports/statements.md
	$(PY) scripts/report_appraisals.py $(DERIVED) $(ASSESSMENTS) --schemes $(SCHEMES) \
	  --out project/reports/appraisals.md
	$(PY) scripts/report_terminology.py --out project/reports/terminology.md

# --- Predicate-group profiles (config/profiles.yaml) -------------------------

PROFILES_CONFIG := config/profiles.yaml
PROFILE_NAMES = $(shell $(PY) scripts/subset_schema.py $(PROFILES_CONFIG) --list)

profiles:
	$(PY) scripts/subset_schema.py $(PROFILES_CONFIG) --out-dir project/profiles

profile: profiles
	@test -n "$(PROFILE)" || { echo "usage: make profile PROFILE=<name> (one of: $(PROFILE_NAMES))"; exit 1; }
	$(PY) scripts/build_profile.py $(PROFILES_CONFIG) $(PROFILE) --owlgen-flags "$(OWLGEN_FLAGS)"

profile-check: profiles
	for p in $(PROFILE_NAMES); do \
	  $(PY) scripts/build_profile.py $(PROFILES_CONFIG) $$p --owlgen-flags "$(OWLGEN_FLAGS)" || exit 1; \
	done

# --- Core tests & parked extensions ------------------------------------------

test:
	$(PY) -m pytest -q tests

extensions:
	$(PY) scripts/build.py extensions

clean:
	rm -rf project build examples/*.derived.yaml patterns/data patterns/*.yaml
