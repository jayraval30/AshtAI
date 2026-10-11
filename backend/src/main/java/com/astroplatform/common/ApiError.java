package com.astroplatform.common;

import java.time.Instant;
import java.util.List;

/**
 * Standard API error response model.
 * Guarantees consistent error formats across all REST controllers.
 */
public record ApiError(
        int status,
        String error,
        String message,
        String path,
        Instant timestamp,
        List<String> details
) {
    public ApiError(int status, String error, String message, String path) {
        this(status, error, message, path, Instant.now(), List.of());
    }
}
