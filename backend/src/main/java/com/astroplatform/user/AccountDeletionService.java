package com.astroplatform.user;

import org.springframework.stereotype.Service;

import java.util.UUID;

/**
 * Service managing user account deletion and right-to-erasure workflows.
 * Cascades removal across all profiles, chat sessions, and audit entries.
 */
@Service
public class AccountDeletionService {

    // TODO: Implement hard/soft deletion with cascade cleanups

    public void scheduleDeletion(UUID userId) {
        // TODO: Enqueue account wipe job
    }
}
