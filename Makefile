.PHONY: sync-claude-plugin check-claude-plugin

sync-claude-plugin:
	python3 scripts/build-distributions.py sync-claude-plugin

check-claude-plugin: sync-claude-plugin
	git diff --exit-code -- src/plugins/claude
	test -z "$$(git status --porcelain --untracked-files=all -- src/plugins/claude)"
