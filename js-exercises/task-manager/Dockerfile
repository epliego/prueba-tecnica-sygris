# Reproducible environment for the task-manager exercise (Node 24).
# The code is baked in with COPY: run.sh rebuilds on every launch, so your
# edits on the host are reflected the next time you run it.
FROM node:24-alpine

# pnpm via corepack, pinned by the "packageManager" field in package.json.
RUN corepack enable

WORKDIR /app

# Dependencies first (cached layer). pnpm install --frozen-lockfile installs the
# exact locked tree from pnpm-lock.yaml (same versions for everyone).
COPY package.json pnpm-lock.yaml ./
RUN pnpm install --frozen-lockfile

COPY review/package.json review/pnpm-lock.yaml ./review/
RUN cd review && pnpm install --frozen-lockfile

# Candidate code (Part 1 + delivery under review).
COPY . .

# Defaults to Part 1; run.sh overrides the command for the review suite.
CMD ["pnpm", "test"]
