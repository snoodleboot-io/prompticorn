---
name: "data-encryption"
description: Implement encryption strategies
---

## Purpose

Protect sensitive data in transit and at rest with vetted primitives and managed keys, so a stolen disk, backup, or network capture reveals nothing.

## Steps

1. **Classify data.** Find sensitive data (credentials, personal, financial, health) and every place it lives, moves, or is backed up.
2. **Encrypt in transit.** TLS 1.2 or later everywhere, including internal service traffic, with certificates validated and automatically renewed.
3. **Encrypt at rest.** Use storage-level encryption as the baseline; add application-level encryption for fields that need protection from administrators.
4. **Use standard algorithms.** Authenticated encryption such as AES-GCM or ChaCha20-Poly1305 from a maintained library; never invent your own.
5. **Manage keys.** Keep keys in a KMS or HSM, separate from the data, with distinct keys per purpose, access control, and logging.
6. **Plan rotation and recovery.** Version keys, rotate on a schedule and after suspected exposure, and test decrypting old data.
7. **Hash, do not encrypt, passwords.** Use argon2id, scrypt, or bcrypt.
8. **Verify.** Scan for plaintext and weak protocols, and test restore from encrypted backups.

## Success Criteria

- No sensitive field appears in plaintext in storage, backups, logs, or traffic captures.
- Keys never sit beside the data they protect or in source control.
- A key rotation was performed and old data remained readable.
- Protocol scanning shows no obsolete versions or weak ciphers.

## Pitfalls

- Encryption without authentication, or reusing a nonce or IV.
- Hardcoding keys or storing them in the same database as the data.
- Encrypting at rest but logging the plaintext.
- Losing the key, and with it the data, because there is no backup or escrow.
