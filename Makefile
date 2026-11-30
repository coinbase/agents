.PHONY: sync-claude-plugin check-claude-plugin

sync-claude-plugin:
	python3 scripts/build-distributions.py --sync-claude-plugin

check-claude-plugin:
	python3 scripts/build-distributions.py --check-claude-plugin
