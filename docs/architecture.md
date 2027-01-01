# How Hemowire works

```text
sender -> receive -> judge -> store -> acknowledge
                                |
                                +-> queue per destination -> deliver -> receiver
```

| File | Job |
|---|---|
| `src/config.blood` | Reads and checks the configuration |
| `src/pipeline.blood` | Filters and edits one message. No files, clock or network |
| `src/receive.blood` | MLLP connections, and the acknowledgement for each message |
| `src/store.blood` | The SQLite queue |
| `src/deliver.blood` | One worker per destination: sending, retries and parking |
| `src/web.blood`, `src/console.blood` | The console and its JSON API |
| `src/engine.blood` | Starts and stops everything |
| `src/tools.blood`, `src/main.blood` | The command line |

Parsing, framing and acknowledgement building come from the [hl7_v2](https://github.com/Blood-Libs/hl7-v2) package. `package.lock` pins every package to an exact commit and hash.

## Delivery guarantees

**At least once, in order, per destination.**

1. A message and its deliveries are saved in one transaction. Only then is `AA` sent. If saving fails, the sender gets `AE` and should try again.
2. A delivery is marked done only after the receiver confirms it. If the engine stops between those two moments, that message is sent again after the restart.
3. If the engine stops after saving but before answering, the sender does not know and sends the message again. It is then stored twice.
4. A message that is waiting for a retry holds back the ones behind it. An update must not overtake the admission it belongs to.
5. A parked message no longer holds the others back. Sending it again later therefore breaks the order, which is why a person has to choose it.

So receivers should recognise a control ID they have already handled.

SQLite runs with `synchronous = FULL`. The tests cover a killed process. They do not cover a power cut, and some disks report a write as finished before it is.

## Acknowledgements

| Reply | When |
|---|---|
| `AA` | Stored, including messages the channel filters out |
| `AE` | Could not be stored. The sender should try again |
| `AR` | Not readable as HL7 v2 in UTF-8, or without a message type or control ID. Stored for inspection, never delivered |

A connection that breaks MLLP framing, or whose message passes 16 MB, is closed without a reply.

## Choices worth knowing

- **One thread per connection.** Interfaces have few, long-lived senders, so this stays simple. The engine refuses to start if a configuration needs more threads than the machine allows.
- **SQLite, not a server.** There is one file to back up, and a lock stops two engines from using it at once.
- **The log never quotes messages.** Errors name the channel and the cause. Text from a receiver is left out too, because it may name a patient.
- **No scripting yet.** Three fixed actions can be checked at start. Scripts would need limits on what they can reach.
