// SPDX-License-Identifier: LicenseRef-Proprietary
// Copyright (c) 2026 Arshad Khalil Redd / DBPrecept. All rights reserved.
// No use/copy/distribute/deploy without written permission. See ../LICENSE.
// 21 options from 4 families of data types, 7-of-21 recovery (overwrites
// prior 7-of-12): Body/biometric 8 + Device/hardware possession 7 +
// Knowledge/secret 2 + Context/behavior/attestation 4 = 21, each slot in
// exactly one family. >=7 distinct, weighted + cross-minimums gate
// (>=1 hardware, >=1 liveness, >=3 of 4 families); weakest-7 cannot pass.
// UNAUDITED REFERENCE ONLY. NOT DEPLOYED. Commitments/attestations only:
// never store raw biometric, template, signal, or identity data on-chain.
pragma solidity ^0.8.24;

contract BavibRecoveryRegistry {
    enum Family { BodyBiometric, DeviceHardwarePossession, KnowledgeSecret, ContextBehaviorAttestation } // counts 8/7/2/4 = 21
    struct Enrollment { bytes32 commitment; uint16 weight; Family family; bool isHardware; bool isLiveness; bool revoked; bool exists; }
    struct Proposal { uint64 executeAfter; uint64 expiresAt; uint16 totalWeight; bool pending; bytes32 presentedHash; }

    uint8 public constant TOTAL_SLOTS = 21;
    uint8 public constant MIN_PRESENTED = 7; // 7-of-21
    address public immutable owner;
    uint16 public immutable thresholdWeight;
    uint64 public immutable delaySeconds;
    mapping(bytes32 => Enrollment) public enrollments; // slotIdHash => enrollment
    mapping(bytes32 => Proposal) public proposals;

    event Enrolled(bytes32 indexed slotIdHash, bytes32 commitment, uint16 weight);
    event Revoked(bytes32 indexed slotIdHash);
    event RecoveryProposed(bytes32 indexed proposalId, uint16 totalWeight, uint64 executeAfter);
    event RecoveryCancelled(bytes32 indexed proposalId);
    event RecoveryExecuted(bytes32 indexed proposalId);

    error NotOwner(); error AlreadyEnrolled(); error BadWeight();
    error ThresholdNotMet(); error CrossMinimumsNotMet(); error DelayNotElapsed();
    error Expired(); error NoPending(); error DuplicateSlot(); error RevokedSlot(); error CountNotMet();

    constructor(uint16 threshold_, uint64 delay_) {
        owner = msg.sender; thresholdWeight = threshold_; delaySeconds = delay_;
    }
    modifier onlyOwner() { if (msg.sender != owner) revert NotOwner(); _; }

    function enroll(bytes32 slotIdHash, bytes32 commitment, uint16 weight, Family family, bool isHardware, bool isLiveness) external onlyOwner {
        Enrollment storage e = enrollments[slotIdHash];
        if (e.exists && !e.revoked) revert AlreadyEnrolled();
        if (weight == 0 || weight > 40) revert BadWeight();
        enrollments[slotIdHash] = Enrollment(commitment, weight, family, isHardware, isLiveness, false, true);
        emit Enrolled(slotIdHash, commitment, weight);
    }
    function revoke(bytes32 slotIdHash) external onlyOwner {
        Enrollment storage e = enrollments[slotIdHash];
        if (!e.exists || e.revoked) revert RevokedSlot();
        e.revoked = true; emit Revoked(slotIdHash);
    }
    function propose(bytes32 proposalId, bytes32[] calldata slotIdHashes) external {
        if (proposals[proposalId].pending) revert NoPending();
        if (slotIdHashes.length < MIN_PRESENTED || slotIdHashes.length > TOTAL_SLOTS) revert CountNotMet();
        uint16 total; bool hw; bool live; uint8 famMask;
        for (uint i = 0; i < slotIdHashes.length; i++) {
            for (uint j = i + 1; j < slotIdHashes.length; j++)
                if (slotIdHashes[i] == slotIdHashes[j]) revert DuplicateSlot();
            Enrollment storage e = enrollments[slotIdHashes[i]];
            if (!e.exists || e.revoked) revert RevokedSlot();
            total += e.weight; famMask |= uint8(1 << uint8(e.family));
            if (e.isHardware) hw = true;
            if (e.isLiveness) live = true;
        }
        uint8 fams; uint8 m = famMask;
        while (m != 0) { fams += m & 1; m >>= 1; }
        if (total < thresholdWeight) revert ThresholdNotMet();
        if (!hw || !live || fams < 3) revert CrossMinimumsNotMet(); // >=3 of 4 families
        uint64 execAfter = uint64(block.timestamp) + delaySeconds;
        proposals[proposalId] = Proposal(execAfter, uint64(block.timestamp) + 7 days,
            total, true, keccak256(abi.encode(slotIdHashes)));
        emit RecoveryProposed(proposalId, total, execAfter);
    }
    function cancel(bytes32 proposalId) external onlyOwner {
        if (!proposals[proposalId].pending) revert NoPending();
        proposals[proposalId].pending = false; emit RecoveryCancelled(proposalId);
    }
    function execute(bytes32 proposalId) external {
        Proposal storage p = proposals[proposalId];
        if (!p.pending) revert NoPending();
        if (block.timestamp < p.executeAfter) revert DelayNotElapsed();
        if (block.timestamp > p.expiresAt) { p.pending = false; revert Expired(); }
        p.pending = false; emit RecoveryExecuted(proposalId);
        // NOTE: production must re-verify presented set/revocation at execution
        // (core library does); do not deploy this reference as-is.
    }
}
