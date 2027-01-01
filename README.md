# Hemowire

[![CI](https://github.com/SaurabBajgai/hemowire/actions/workflows/ci.yml/badge.svg)](https://github.com/SaurabBajgai/hemowire/actions/workflows/ci.yml)

A small HL7 v2 interface engine in one program. It receives messages over MLLP, filters and edits them, and delivers each one to files, HTTP endpoints or other MLLP systems. The whole setup is one text file you can keep in Git.

It is a new, much smaller alternative to engines such as Mirth Connect, for simple interfaces. It cannot run Mirth channels.

Written in [Blood](https://blood-lang.org).

> [!WARNING]
> **Do not use Hemowire with real patient data.** It is a pre-release, nobody outside the project has reviewed its security, and Blood itself is pre-alpha. It has no encryption, user accounts or audit log yet. [What is missing](docs/compliance.md)

![The console: channel totals, a list of messages, and one message with a field its channel changed marked in yellow](docs/console.png)

## What it does

- **Keeps what it accepts.** A message is saved to disk before its sender is told "accepted". If saving fails, the sender is asked to send it again.
- **Keeps the order.** Each destination gets messages in the order they arrived. While one is being retried, later ones wait behind it.
- **Retries, then asks you.** Failed deliveries are tried again with growing pauses, then parked. You can send them again from the console.
- **Shows what changed.** The console shows the received and sent versions field by field, with the changes marked. Patient fields are hidden until you choose to show them.
- **Refuses mistakes early.** A misspelt setting or an unencrypted connection to another machine stops the engine at start.

A delivery can happen twice after a crash, so receivers should ignore a control ID they have already handled. [Delivery guarantees](docs/architecture.md#delivery-guarantees)

## Try it

You need [Blood 0.0.30](https://github.com/anomalyco/blood/releases/tag/v0.0.30) and one of these:

- a Mac with Apple silicon, macOS 15 or newer, and Xcode Command Line Tools
- 64-bit Linux with Clang. CI tests Ubuntu 24.04 on x86-64

```sh
git clone https://github.com/SaurabBajgai/hemowire
cd hemowire
blood pkg fetch
mkdir -p build
blood build -o build/hemowire
./build/hemowire run examples/demo.toml
```

In a second terminal, send some made-up messages:

```sh
./build/hemowire sample 30 > build/samples.hl7
./build/hemowire send build/samples.hl7 127.0.0.1:2575
```

Then open <http://127.0.0.1:8475>.

## Commands

| Command | What it does |
|---|---|
| `hemowire run CONFIG` | Starts the engine. Stop it with Ctrl+C |
| `hemowire check CONFIG` | Checks a configuration file and stops |
| `hemowire view FILE` | Shows each message in a file, field by field |
| `hemowire send FILE IP:PORT` | Sends each message in a file over MLLP and waits for its acknowledgement |
| `hemowire sample COUNT` | Prints made-up messages |

## A channel

```toml
database = "data/hemowire.db"

[[channel]]
name = "lab-results"
listen = "127.0.0.1:2575"
accept = ["ORU^R01"]

[[channel.transform]]
action = "set"
path = "MSH-5"
value = "EHR"

[[channel.destination]]
name = "archive"
type = "file"
path = "data/lab-results"
```

[All settings](docs/configuration.md)

## How it is tested

`blood test` runs the unit tests. [`tests/e2e.py`](tests/e2e.py) then runs the built program against a sender and receivers written separately in Python. One of its checks sends 10,000 messages and force-kills the engine twice on the way. Every accepted message must arrive, in order.

On an M1 Pro MacBook Pro that check took in 1,300 to 1,800 messages a second from one sender, lost none, and used about 30 MB of memory. It covers a killed program, not a power cut.

## Not there yet

TLS, sign-in, an audit log, automatic deletion of old messages, scripting, database and SFTP connections, text encodings other than UTF-8, batch files (FHS and BHS), and importing channels from other engines.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Report security problems [privately](SECURITY.md). Never put real patient data in an issue, test or pull request.

## How it was made

Most of the code, tests and documentation were written by an AI coding agent, directed by [Saurab Bajgain](https://github.com/SaurabBajgai). Judge it by its tests and by reading it, as you would any new project.

## License

[Apache-2.0](LICENSE). The program includes parts of other projects, listed in [NOTICE](NOTICE).

HL7 is a registered trademark of Health Level Seven International, which does not endorse this project. Mirth is a trademark of its owner. Hemowire is not connected to it and contains none of its code.
