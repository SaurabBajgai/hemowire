# Configuration

One TOML file describes the whole engine. Check it with `hemowire check FILE`. Unknown settings are refused, so a typo cannot silently switch off a filter. Changes take effect when you restart.

Relative paths start from the folder you run `hemowire` in.

## Top level

| Setting | Default | Meaning |
|---|---|---|
| `database` | required | The SQLite file that holds every message. New folders are made readable by your user only |
| `web_port` | `8475` | Port of the console. It always listens on `127.0.0.1` |
| `allow_remote_plaintext` | `false` | Allows unencrypted connections to and from other machines. See [below](#other-machines) |

## `[[channel]]`

| Setting | Default | Meaning |
|---|---|---|
| `name` | required | Letters, digits, `-` and `_`. Renaming a channel leaves its waiting messages behind |
| `listen` | required | `ip:port` to receive MLLP on. Serves 8 senders at once |
| `accept` | all | Message types to accept, such as `"ORU^R01"`, or `"ADT"` for every ADT event |

Messages of other types are acknowledged and stored as "filtered", but not delivered.

## `[[channel.transform]]`

Steps run from top to bottom. Each has an `action` and a `path`.

| Action | Also needs | Effect |
|---|---|---|
| `set` | `value` | Writes the text. Characters such as `^` are escaped for you |
| `copy` | `from` | Copies a field with its structure |
| `clear` | | Empties the field |

Paths count from 1: `PID-5` is a field, `PID-5.1` a component, `PID-3(2).1` a component of the second repetition, and `OBX[2]-5` a field of the second OBX segment. A step does nothing when the message has no such segment.

`MSH-1`, `MSH-2`, `MSH-9` and `MSH-10` cannot be changed, because parsing and acknowledgements depend on them.

A channel without steps delivers exactly the bytes it received. With steps, segments are written with the standard carriage return ending.

## `[[channel.destination]]`

Each channel needs at least one. Every destination has its own queue, so a slow one does not hold up the others.

| Setting | Default | Meaning |
|---|---|---|
| `name` | required | Unique in the channel. Renaming it leaves its waiting messages behind |
| `type` | required | `file`, `http` or `mllp` |
| `max_attempts` | `10` | Tries before a message is parked as failed |

| Type | Setting | Delivered when | Parked at once when |
|---|---|---|---|
| `file` | `path`, a folder | The file is written | |
| `http` | `url` | The answer is 200 to 299 | The answer is 400 to 499, except 408 and 429 |
| `mllp` | `address`, an `ip:port` | The reply is `AA` or `CA` for the same control ID | The reply is `AR` or `CR` |

Anything else is tried again after 1 second, then 2, 4 and so on, up to 5 minutes.

HTTP requests are `POST`s with the message as the body, the type `application/hl7-v2; charset=utf-8`, and an `Idempotency-Key` that stays the same when a delivery is repeated.

## Other machines

MLLP and HTTP are not encrypted here, so Hemowire only talks to its own machine by default. To reach another one, run a TLS tunnel such as stunnel on both ends and point Hemowire at the local side.

`allow_remote_plaintext = true` removes this check. Anyone on the network path can then read and change messages. Use it only with made-up data.
