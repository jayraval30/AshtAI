package com.astroplatform.common;

import org.springframework.stereotype.Component;

import java.time.Instant;
import java.time.ZoneOffset;
import java.time.ZonedDateTime;

/**
 * Clock abstraction for reproducible time mocking during testing.
 */
@Component
public class Clock {

    public Instant now() {
        return Instant.now();
    }

    public ZonedDateTime utcNow() {
        return ZonedDateTime.now(ZoneOffset.UTC);
    }
}
