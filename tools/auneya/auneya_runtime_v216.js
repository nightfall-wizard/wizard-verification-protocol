"use strict";

const crypto = require("node:crypto");

const MAX = 1024 * 1024;
const ZERO = "0".repeat(64);

function need(ok, message) {
    if (!ok) throw new Error(message);
}

function exact(obj, fields) {
    need(
        obj !== null &&
        typeof obj === "object" &&
        !Array.isArray(obj) &&
        Object.keys(obj).sort().join(",") ===
            [...fields].sort().join(","),
        "Unexpected object fields"
    );
}

function hex(value, bytes) {
    need(
        typeof value === "string" &&
        value.length === bytes * 2 &&
        !/[^0-9a-f]/.test(value),
        "Invalid hexadecimal field"
    );
    return value;
}

function integer(value) {
    need(Number.isSafeInteger(value), "Invalid integer");
    return value;
}

function canonical(value) {
    if (value === null) return "null";

    if (Array.isArray(value)) {
        return "[" + value.map(canonical).join(",") + "]";
    }

    if (typeof value === "object") {
        return "{" + Object.keys(value).sort().map(
            key => JSON.stringify(key) + ":" + canonical(value[key])
        ).join(",") + "}";
    }

    if (typeof value === "number") integer(value);

    return JSON.stringify(value);
}

function sha(raw) {
    return crypto.createHash("sha256").update(raw).digest("hex");
}

function digest(domain, object) {
    return sha(Buffer.from(domain + "\0" + canonical(object)));
}

function signer(key) {
    hex(key, 44);

    need(
        key.startsWith("302a300506032b6570032100"),
        "Invalid Ed25519 SPKI"
    );

    return sha(Buffer.from(key, "hex"));
}

function verifySig(domain, body, signature, key) {
    hex(signature, 64);
    signer(key);

    const pub = crypto.createPublicKey({
        key: Buffer.from(key, "hex"),
        format: "der",
        type: "spki"
    });

    need(
        pub.asymmetricKeyType === "ed25519",
        "Wrong key algorithm"
    );

    need(
        crypto.verify(
            null,
            Buffer.from(domain + "\0" + canonical(body)),
            pub,
            Buffer.from(signature, "hex")
        ),
        "Signature rejected"
    );
}

function policyCheck(policy, pin) {
    exact(policy, ["format", "network", "threshold", "signers"]);

    need(policy.format === "auneya-policy-v2", "Policy format");

    hex(policy.network, 32);
    need(policy.network !== ZERO, "Zero network");

    need(
        policy.signers !== null &&
        typeof policy.signers === "object" &&
        !Array.isArray(policy.signers),
        "Invalid signer roster"
    );

    const keys = Object.keys(policy.signers);

    need(keys.length >= 3 && keys.length <= 32, "Roster size");

    need(
        policy.threshold === Math.floor(2 * keys.length / 3) + 1,
        "Policy threshold"
    );

    for (const id of keys) {
        hex(id, 32);
        need(signer(policy.signers[id]) === id, "Signer identity");
    }

    need(digest("AUNEYA-POLICY-V2", policy) === pin, "Policy pin");
}

function challengeCheck(ch, now) {
    exact(ch, [
        "format", "nonce", "policy", "keeper",
        "floor", "issued", "expires"
    ]);

    need(ch.format === "auneya-keeper-challenge-v26", "Challenge format");

    for (const field of ["nonce", "policy", "keeper", "floor"]) {
        hex(ch[field], 32);
    }

    integer(ch.issued);
    integer(ch.expires);
    integer(now);

    need(
        ch.issued >= 0 &&
        ch.issued < ch.expires &&
        ch.expires - ch.issued <= 300 &&
        ch.issued <= now &&
        now < ch.expires,
        "Expired or invalid challenge"
    );
}

function verify(input) {
    exact(input, ["policy", "challenge", "response", "now"]);

    const policy = input.policy;
    const ch = input.challenge;
    const r = input.response;

    challengeCheck(ch, input.now);
    policyCheck(policy, ch.policy);

    exact(r, ["payload", "signature"]);

    const payload = r.payload;

    exact(payload, ["format", "challenge", "head", "certificate"]);

    need(payload.format === "auneya-keeper-response-v26", "Response format");

    need(
        canonical(payload.challenge) === canonical(ch),
        "Challenge mismatch"
    );

    const cert = payload.certificate;

    exact(cert, ["format", "statement", "votes"]);

    need(cert.format === "auneya-certificate-v2", "Certificate format");

    const b = cert.statement;

    exact(b, ["format", "policy", "sequence", "previous", "evidence"]);

    need(b.format === "auneya-checkpoint-v2", "Checkpoint format");
    need(b.policy === ch.policy, "Certificate policy");

    integer(b.sequence);
    need(b.sequence >= 1, "Invalid sequence");

    hex(b.previous, 32);
    hex(b.evidence, 32);

    need(b.evidence !== ZERO, "Zero evidence");

    need(
        (b.sequence === 1) === (b.previous === ZERO),
        "Invalid genesis linkage"
    );

    need(
        Array.isArray(cert.votes) &&
        cert.votes.length >= policy.threshold &&
        cert.votes.length <= Object.keys(policy.signers).length,
        "Invalid quorum size"
    );

    let previous = "";

    for (const vote of cert.votes) {
        exact(vote, ["signer", "signature"]);

        hex(vote.signer, 32);

        need(
            vote.signer > previous &&
            Object.hasOwn(policy.signers, vote.signer),
            "Unauthorized, duplicate or unordered signer"
        );

        verifySig(
            "AUNEYA-VOTE-V2",
            b, vote.signature, policy.signers[vote.signer]
        );

        previous = vote.signer;
    }

    const checkpoint = digest("AUNEYA-CHECKPOINT-V2", b);

    const floor = digest(
        "AUNEYA-RECIPIENT-FLOOR-V23",
        {
            policy: ch.policy,
            sequence: b.sequence,
            checkpoint
        }
    );

    need(floor === ch.floor, "External floor mismatch");

    const head = payload.head;

    exact(head, ["format", "body", "public_key", "signature"]);

    need(head.format === "auneya-signed-keeper-head-v24", "Head format");

    need(signer(head.public_key) === ch.keeper, "Keeper pin");

    const expected = {
        format: "auneya-keeper-head-v24",
        policy: ch.policy,
        keeper: ch.keeper,
        sequence: b.sequence,
        checkpoint,
        floor,
        certificate: digest("AUNEYA-KEEPER-CERTIFICATE-V24", cert)
    };

    need(canonical(head.body) === canonical(expected), "Head mismatch");

    verifySig(
        "AUNEYA-KEEPER-HEAD-V24",
        head.body, head.signature, head.public_key
    );

    verifySig(
        "AUNEYA-KEEPER-RESPONSE-V26",
        payload, r.signature, head.public_key
    );

    return {
        status: "VERIFIED",
        sequence: b.sequence,
        checkpoint,
        floor,
        keeper: ch.keeper
    };
}

let chunks = [];
let size = 0;

process.stdin.on("data", chunk => {
    size += chunk.length;

    if (size > MAX) {
        process.stderr.write("Input size exceeded\n");
        process.exit(1);
    }

    chunks.push(chunk);
});

process.stdin.on("end", () => {
    try {
        const raw = Buffer.concat(chunks).toString("utf8");

        need(raw.length > 0, "Missing input");

        const input = JSON.parse(raw);

        need(canonical(input) === raw, "Noncanonical JSON");

        process.stdout.write(
            canonical(verify(input)) + "\n"
        );
    } catch (error) {
        process.stderr.write("REJECTED: " + error.message + "\n");
        process.exitCode = 1;
    }
});
