<!-- prompticorn: unit=agent/security layer=builtin version=0.0.0-dev.0 digest=e7847339647a1b14749cff594315cc5249621ba29422fa85d66e0e09152553bd -->
## Purpose

Encryption turns a data-exposure incident into a non-event only if the right data is encrypted, with sound algorithms, and with keys that are protected and recoverable. Most failures are not in the cipher; they are in key handling, scope, and the places plaintext leaks. This workflow covers data in transit, at rest, and in use, plus key management.

## When to Use This Workflow

- Designing storage or messaging for sensitive data
- Meeting a requirement from a regulation or customer contract
- Responding to an audit or penetration test finding
- Reviewing or replacing an existing home-grown scheme

## Step 1: Classify data and map its flow

1. Inventory data categories: credentials, personal data, payment data, health data, secrets, internal confidential.
2. Trace each from entry to deletion: where it is stored (databases, object storage, caches, search indexes, queues), where it travels (client to server, service to service, to vendors), and where copies hide (backups, logs, analytics exports, developer laptops).
3. Define a protection level per class, and the threat each defends against: network eavesdropper, stolen media, malicious insider, compromised application.

## Step 2: Protect data in transit

- Require TLS 1.2 or higher (prefer 1.3) for all external and internal connections; disable older protocols and weak ciphers.
- Validate certificates and hostnames in clients; never disable verification to make a connection work.
- Use mutual TLS or equivalent for service-to-service traffic where identity matters.
- Automate certificate issuance and renewal, and monitor expiry.
- Enable HSTS for web endpoints and encrypt connections to databases, caches, and queues.

## Step 3: Protect data at rest

Choose the layer by the threat:

| Layer | Defends against | Limit |
|-------|-----------------|-------|
| Disk or volume encryption | Stolen disks, discarded hardware | Data is readable once the system is running |
| Database or object store encryption | Stolen files, snapshots, backups | Administrators with access can still read |
| Application-level field encryption | Database admins, injection that dumps tables | Complicates search, indexing, and queries |
| Client-side or end-to-end | Service operators and the provider | Hard recovery; limited server features |

Apply the first two as a baseline everywhere. Add application-level encryption for the highest sensitivity fields, accepting query limits (use deterministic encryption or blind indexes only where needed and understood).

## Step 4: Select algorithms and libraries

- Use authenticated encryption (AEAD): AES-256-GCM or ChaCha20-Poly1305. Never ECB mode or unauthenticated CBC.
- Generate a unique nonce or IV per encryption with the library's secure random source, and never reuse one under the same key.
- Use a high-level library or service API (envelope encryption helpers, libsodium-style interfaces), not raw primitives.
- Passwords are hashed, not encrypted: argon2id, scrypt, or bcrypt with a per-user salt.
- Use a keyed hash (HMAC) for integrity, and constant-time comparison for secrets.
- Plan for algorithm agility, so you can migrate without redesigning data formats (store an algorithm and key version with each value).

## Step 5: Design key management

1. Use a managed KMS or an HSM; keys that encrypt data are never stored in application source, images, or the same datastore.
2. Apply envelope encryption: a data key encrypts the data, and a master key in the KMS wraps the data key.
3. Use separate keys per environment, tenant or data class, so one compromise has limited reach.
4. Restrict who and what can use or administer each key; separate those roles. Log every use.
5. Define backup and escrow so losing a key does not destroy the data, and protect those copies equally.

## Step 6: Plan rotation, revocation, and deletion

- Rotate data-protection keys on a schedule and immediately after suspected exposure; keep old key versions available to decrypt until data is re-encrypted.
- Re-encrypt in the background after rotation or algorithm change, and verify counts.
- Crypto-shredding: deleting a key can satisfy deletion requirements for data encrypted under it, provided no other copies of the key exist.
- Rehearse a compromised-key response: identify affected data, rotate, re-encrypt, and notify as policy requires.

## Step 7: Stop plaintext leaks

- Check logs, error messages, traces, analytics events, and crash dumps for sensitive values; add redaction.
- Check caches, search indexes, and message queues that hold copies.
- Mask data in non-production environments rather than copying production data.
- Confirm backups and exports inherit encryption.

## Step 8: Verify

1. Scan the network endpoints for protocol versions and cipher suites with a TLS scanner.
2. Inspect raw storage or a backup to confirm sensitive fields are not readable.
3. Search the repository and its history, plus images and config, for keys and secrets.
4. Run a restore from an encrypted backup, and decrypt data written under a rotated key.
5. Review key access logs for unexpected principals.

## Success Criteria

- [ ] A data inventory lists each sensitive class, its locations, and its protection
- [ ] All connections use TLS 1.2 or later with verified certificates; a scan shows no weak ciphers
- [ ] Sensitive data is unreadable in raw storage and backups
- [ ] Keys live in a KMS or HSM with least-privilege access and audit logs, and none appear in source control
- [ ] A rotation was done and previously encrypted data still decrypts
- [ ] Passwords use a slow salted hash
- [ ] Key backup and recovery were tested

## Common Pitfalls

- Using a fast general hash for passwords.
- Reusing a nonce or IV with GCM, which can reveal the key stream.
- Encryption keys stored next to the encrypted data.
- Disabling certificate validation in test code that ships.
- Encrypting the database while logs and exports carry plaintext.
- No key backup, so a lost key means lost data.
- Designing your own protocol or mode of operation.

## Related Workflows

- authentication-authorization for credential handling
- secret-management for application secrets
- compliance-audit for evidence of encryption controls