# Privacy, security and clinical safety

Hemowire is not certified or approved for anything, and this page is not legal advice. It lists what the software does and does not do, for people who have to judge that. Today the answer for real patient data is no.

## In place

| Topic | What Hemowire does |
|---|---|
| Network | Uses only its own machine unless `allow_remote_plaintext` is set |
| Outside contact | Sends no usage data and does not check for updates |
| Logs | Hold no message content |
| Files | New data folders can be read by your user only |
| Console | Refuses requests from other sites, and hides patient fields until asked. Hiding is for onlookers: the data is still in the browser |
| Supply chain | Packages are pinned by commit and hash, and CI actions by commit |

## Missing

| Gap | Effect |
|---|---|
| No TLS | Traffic needs a separate tunnel |
| No encryption of stored data | The database and files are readable to anyone with your account or the disk. Use full disk encryption |
| No sign-in | Anyone with an account on the machine can open the console |
| No audit log | You cannot show who looked at a record |
| No automatic deletion | Messages stay until you delete the database |
| No outside security review | Hemowire, Blood and its libraries are all new |

## Rules that may apply to you

Whoever runs the software is responsible for these. Hemowire does not meet them for you.

- **UK GDPR and the Data Protection Act 2018.** Health data needs extra protection, and usually an impact assessment.
- **DCB0129 and DCB0160.** The NHS England clinical safety standards for makers and for users of health IT. Hemowire has no clinical safety case, hazard log or clinical safety officer.
- **NHS Data Security and Protection Toolkit**, for organisations with access to NHS patient data.
- **HIPAA**, in the United States. Its Security Rule covers access control, audit and transmission security, which are missing here.
- **Medical device law.** Hemowire moves and edits messages and is not meant for diagnosis or treatment decisions. Changing that purpose may change how it is regulated.

## Test data

Use `hemowire sample`, or other data that was made up from the start. Real messages with the names removed can still identify someone.
