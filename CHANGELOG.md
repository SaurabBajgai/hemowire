# Changelog

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org).

## [Unreleased]

First version.

### Added

- Channels that receive HL7 v2 over MLLP, filter by message type, and set, copy or clear fields.
- Delivery to files, HTTP and MLLP, in order, with retries and parking.
- A durable SQLite queue. Messages are stored before they are acknowledged.
- A local console with totals, a field by field view, changes, and a button to send failed messages again.
- The commands `run`, `check`, `view`, `send` and `sample`.
