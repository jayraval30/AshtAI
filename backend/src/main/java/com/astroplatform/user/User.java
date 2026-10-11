package com.astroplatform.user;

import java.time.Instant;
import java.util.UUID;

/**
 * User account domain model.
 */
public class User {
    private UUID id;
    private String email;
    private String passwordHash;
    private String language;
    private String plan;
    private Instant createdAt;
    private Instant updatedAt;

    // TODO: Add JPA annotations and getters/setters
}
