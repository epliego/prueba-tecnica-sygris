# Shortcuts over run.sh. Same Docker environment for everyone.
#
#   make js-test      make php-test      make verify
#   make js-review    make php-review
#   make js-shell     make php-shell

.PHONY: help js-test js-review js-shell php-test php-review php-shell verify

help:
	@grep -E '^#' Makefile | sed 's/^# \{0,1\}//'
	@echo ""
	@./run.sh help

js-test:
	@./run.sh js test

js-review:
	@./run.sh js review

js-shell:
	@./run.sh js shell

php-test:
	@./run.sh php test

php-review:
	@./run.sh php review

php-shell:
	@./run.sh php shell

verify:
	@./run.sh verify
