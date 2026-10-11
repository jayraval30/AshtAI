package com.astroplatform.common;

import org.springframework.stereotype.Component;

import java.util.UUID;

/**
 * Identifier generator utility.
 * Centralizes UUID v4 / v7 generation.
 */
@Component
public class IdGenerator {

    public UUID newUuid() {
        return UUID.randomUUID();
    }

    public String newUuidString() {
        return UUID.randomUUID().toString();
    }
}
