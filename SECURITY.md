# Responsible use and disclosure

The harness is designed for synthetic prompts on loopback. Keep llama-server bound to 127.0.0.1. Do not use an untrusted model endpoint for private data. Review model provenance and verify locally pinned weights before deployment.

Treat results, machine logs and server replies as sensitive until inspected. Remove hostnames, authentication headers and private paths before sharing. An exposed credential should be revoked by its owner.

For vulnerabilities, use GitHub private vulnerability reporting if enabled or contact the maintainer through an available private channel. Public issues should only contain non-sensitive reproductions.
