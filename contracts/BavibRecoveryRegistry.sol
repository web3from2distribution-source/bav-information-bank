// SPDX-License-Identifier: LicenseRef-Proprietary
// Copyright (c) 2026 Arshad Khalil Redd / DBPrecept. All rights reserved.
// No use/copy/distribute/deploy without written permission. See ../LICENSE.
// LOGIN vs RECOVERY separated (Mr. Redd, word for word): "3 to enter, 7
// to recover out of 21"; "3 to enter: Body + Device + Context, Knowledge
// recovery only".
// LOGIN: exactly 3, 1 Body + 1 Device + 1 Context, chosen from the 21 at
// enrollment, all 3 required, no substitutes (verifyLogin). Knowledge
// (offline knowledge variable/PIN) is recovery-only, never login; login index 2 maps
// to Family.ContextBehaviorAttestation (enum 3), skipping Knowledge (2).
// RECOVERY only: ANY 7 distinct enrolled/live of 21 mount to recover.
// Weight/families/hardware/liveness are advisory scoring in the event,
// never blocking. Weakest-7 CAN pass -- risk labeled plain in docs/site.
// Recovery execution clears the login set.
// PRICING: first GB free, then triple $0.05 = $0.15/GB/month (15 cents),
// designed PQ-safe/recoverable; NOT proven always recoverable. Unaudited.
// UNAUDITED REFERENCE ONLY. NOT DEPLOYED. Commitments/attestations only:
// never store raw biometric, template, signal, or identity data on-chain.
pragma solidity ^0.8.24;

contract BavibRecoveryRegistry {
    enum Family { BodyBiometric, DeviceHardwarePossession, KnowledgeSecret, ContextBehaviorAttestation } // counts 8/7/2/4 = 21
    struct Enrollment { bytes32 commitment; uint16 weight; Family family; bool isHardware; bool isLiveness; bool revoked; bool exists; }
    struct Proposal { uint64 executeAfter; uint64 expiresAt; uint16 totalWeight; bool pending; bytes32 presentedHash; bytes32[] presented; }

    uint8 public constant TOTAL_SLOTS = 21;
    uint8 public constant MIN_PRESENTED = 7; // 7-of-21
    address public immutable owner;
    uint16 public immutable advisoryThresholdWeight; // advisory only
    uint64 public immutable delaySeconds;
    mapping(bytes32 => Enrollment) public enrollments; // slotIdHash => enrollment
    mapping(bytes32 => Proposal) public proposals;
    bytes32[3] public loginSet; // LOGIN: [Body, Device, Context]; Knowledge recovery-only
    bool public loginSetChosen;

    event LoginSetChosen(bytes32 loginSetHash);
    event Enrolled(bytes32 indexed slotIdHash, bytes32 commitment, uint16 weight);
    event Revoked(bytes32 indexed slotIdHash);
    event RecoveryProposed(bytes32 indexed proposalId, uint16 totalWeight, uint64 executeAfter);
    event RecoveryAdvisory(bytes32 indexed proposalId, uint16 advisoryWeight, uint16 advisoryThreshold, uint8 familyCount, bool hasHardware, bool hasLiveness);
    uint16 public constant BASE_PRICE_CENTS_PER_GB_MONTH = 5; // $0.05 existing
    uint16 public constant PRICE_CENTS_PER_GB_MONTH = 15; // triple: $0.15
    uint16 public constant FREE_GB = 1; // first GB free (existing design)
    /// Monthly price in USD cents: first GB free, then 15 cents/GB.
    function quoteMonthlyCents(uint256 gigabytes) external pure returns (uint256) {
        if (gigabytes <= FREE_GB) return 0;
        return (gigabytes - FREE_GB) * PRICE_CENTS_PER_GB_MONTH;
    }
    event RecoveryCancelled(bytes32 indexed proposalId);
    event RecoveryExecuted(bytes32 indexed proposalId);

    error NotOwner(); error AlreadyEnrolled(); error BadWeight();
     error DelayNotElapsed();
    error Expired(); error NoPending(); error DuplicateSlot(); error RevokedSlot(); error CountNotMet();
    error LoginFamilyMismatch(); error LoginAlreadyChosen(); error NoLoginSet(); error ZeroValue(); error BadConfig();

    constructor(uint16 threshold_, uint64 delay_) {
        if (threshold_ == 0 || threshold_ > 321) revert BadConfig();
        if (delay_ >= 7 days) revert BadConfig(); // TTL fixed 7d must exceed delay
        owner = msg.sender; advisoryThresholdWeight = threshold_; delaySeconds = delay_;
    }
    modifier onlyOwner() { if (msg.sender != owner) revert NotOwner(); _; }

    uint8 public liveEnrollments;
    function enroll(bytes32 slotIdHash, bytes32 commitment, uint16 weight, Family family, bool isHardware, bool isLiveness) external onlyOwner {
        if (slotIdHash == bytes32(0) || commitment == bytes32(0)) revert ZeroValue();
        Enrollment storage e = enrollments[slotIdHash];
        if ((!e.exists || e.revoked) && liveEnrollments >= TOTAL_SLOTS) revert CountNotMet();
        if (e.exists && !e.revoked) revert AlreadyEnrolled();
        if (weight == 0 || weight > 40) revert BadWeight();
        if (!e.exists || e.revoked) liveEnrollments++;
        enrollments[slotIdHash] = Enrollment(commitment, weight, family, isHardware, isLiveness, false, true);
        emit Enrolled(slotIdHash, commitment, weight);
    }
    /// LOGIN: choose exactly 3: index 0 Body, 1 Device, 2 Context
    /// (enum 3). Knowledge (enum 2) rejected: recovery-only, never login.
    function chooseLoginSet(bytes32[3] calldata slotIdHashes) external onlyOwner {
        if (loginSetChosen) revert LoginAlreadyChosen();
        uint8[3] memory loginFamilies = [uint8(0), uint8(1), uint8(3)];
        for (uint i = 0; i < 3; i++) {
            Enrollment storage e = enrollments[slotIdHashes[i]];
            if (!e.exists || e.revoked) revert RevokedSlot();
            if (uint8(e.family) != loginFamilies[i]) revert LoginFamilyMismatch();
            loginSet[i] = slotIdHashes[i];
        }
        loginSetChosen = true;
        emit LoginSetChosen(keccak256(abi.encode(slotIdHashes)));
    }
    /// LOGIN check: exactly the chosen 3, all live. No substitutes;
    /// Knowledge/recovery variables do not log in. View only.
    function verifyLogin(bytes32[3] calldata slotIdHashes) external view returns (bool) {
        if (!loginSetChosen) revert NoLoginSet();
        for (uint i = 0; i < 3; i++) {
            if (slotIdHashes[i] != loginSet[i]) return false;
            Enrollment storage e = enrollments[slotIdHashes[i]];
            if (!e.exists || e.revoked) return false;
        }
        return true;
    }
    function revoke(bytes32 slotIdHash) external onlyOwner {
        Enrollment storage e = enrollments[slotIdHash];
        if (!e.exists || e.revoked) revert RevokedSlot();
        e.revoked = true; liveEnrollments--; emit Revoked(slotIdHash);
    }
    function propose(bytes32 proposalId, bytes32[] calldata slotIdHashes) external {
        if (proposalId == bytes32(0)) revert ZeroValue();
        if (proposals[proposalId].pending) revert NoPending();
        if (proposals[proposalId].presentedHash != bytes32(0)) revert NoPending(); // no id reuse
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
        // Plain any-7 gate: total/fams/hw/live are advisory scoring only.
        emit RecoveryAdvisory(proposalId, total, advisoryThresholdWeight, fams, hw, live);
        uint64 execAfter = uint64(block.timestamp) + delaySeconds;
        Proposal storage np = proposals[proposalId];
        np.executeAfter = execAfter; np.expiresAt = uint64(block.timestamp) + 7 days;
        np.totalWeight = total; np.pending = true;
        np.presentedHash = keccak256(abi.encode(slotIdHashes));
        for (uint i = 0; i < slotIdHashes.length; i++) np.presented.push(slotIdHashes[i]);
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
        // Re-verify at execution: revocation during delay blocks (any-7 count).
        if (p.presented.length < MIN_PRESENTED || p.presented.length > TOTAL_SLOTS) revert CountNotMet();
        for (uint i = 0; i < p.presented.length; i++) {
            Enrollment storage e = enrollments[p.presented[i]];
            if (!e.exists || e.revoked) revert RevokedSlot();
        }
        p.pending = false;
        for (uint i = 0; i < p.presented.length; i++) {
            enrollments[p.presented[i]].revoked = true; // anti-replay: re-enroll fresh
            liveEnrollments--;
            emit Revoked(p.presented[i]);
        }
        loginSetChosen = false; // recovery resets login: choose fresh login 3
        delete loginSet;
        emit RecoveryExecuted(proposalId);
        // NOTE: slot-id hashes alone are not proof of possession; production
        // needs per-slot challenge-response verification before propose.
    }
}
