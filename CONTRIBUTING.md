# Contributing

Thanks for helping. For anything larger than a fix, open an issue first so we can agree on the shape.

## Rules that protect people

- **Never share real patient data**, in any form, including "anonymised" messages and screenshots. Use `hemowire sample`. If you find some here, report it [privately](SECURITY.md).
- **Bring only code you may share.** Do not copy from your employer, from a closed product, or from another interface engine. Work from the public HL7 standard.

## Set up

Install [Blood 0.0.30](https://github.com/anomalyco/blood/releases/tag/v0.0.30) and Python 3.10 or newer.

```sh
blood pkg fetch
blood test
blood lint
mkdir -p build
blood build -o build/hemowire
python3 tests/e2e.py build/hemowire
```

## Code

- Put rules in pure functions and test them there. Use `tests/e2e.py` for behaviour that needs real sockets, files or crashes.
- A fix comes with a test that fails without it.
- Messages for users say what is wrong and what to do about it. They never contain message content.
- Start each source file with `// SPDX-License-Identifier: Apache-2.0`.
- A new dependency needs a reason, a compatible license and an entry in `NOTICE`.

## Commits

- Use [Conventional Commits](https://www.conventionalcommits.org): `feat(store): keep failed deliveries`. One change per commit, and every commit builds.
- Sign off with `git commit -s`. This confirms the [Developer Certificate of Origin](https://developercertificate.org): you have the right to submit the work under this license.
- If an AI tool wrote a good part of a change, say so in the pull request. You are still responsible for it.
- Add a line to `CHANGELOG.md` when users will notice the change.

## Review

Work in a fork and open a pull request against `main`. It is merged when:

- a [code owner](.github/CODEOWNERS) has approved the latest version. New commits need a new approval
- the checks pass on macOS and Linux, and every commit is signed off
- every review comment is settled

GitHub does not let people approve their own pull requests. While there is only one code owner, they merge their own changes without that approval, still through a pull request and after the checks pass. This exception ends when a second code owner joins.

## Versions

Versions follow [Semantic Versioning](https://semver.org). Before 1.0, a minor version may break things, and the changelog says so.
