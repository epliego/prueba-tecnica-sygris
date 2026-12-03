# Reproducible environment for the aggregator exercise (PHP 8.4 + PHPUnit 12).
# The code is baked in with COPY: run.sh rebuilds on every launch, so your
# edits on the host are reflected the next time you run it.
FROM php:8.4-cli-alpine

# Composer (official binary).
COPY --from=composer:2 /usr/bin/composer /usr/bin/composer

# PHPUnit 12 needs mbstring, dom, xml, xmlwriter and tokenizer; all of them
# already ship with php:8.4-cli-alpine, so no extra extension install is needed.

# Composer runs as root inside the container; silence the warning.
ENV COMPOSER_ALLOW_SUPERUSER=1

WORKDIR /app

# Dependencies first (cached layer). The composer.lock* glob copies the lock
# file if it exists, without failing when it has not been generated yet.
COPY composer.json composer.lock* ./
RUN composer install --no-interaction --no-progress

COPY review/composer.json review/composer.lock* ./review/
RUN cd review && composer install --no-interaction --no-progress

# Candidate code (Part 1 + delivery under review).
COPY . .

# Defaults to Part 1; run.sh overrides the command for the review suite.
CMD ["composer", "test"]
