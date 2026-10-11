package com.astroplatform.profile;

import java.time.LocalDate;
import java.time.LocalTime;
import java.util.UUID;

/**
 * Birth profile domain entity.
 */
public class BirthProfile {
    private UUID id;
    private UUID userId;
    private String name;
    private LocalDate birthDate;
    private LocalTime birthTime;
    private String place;
    private double latitude;
    private double longitude;
    private String timezone;
    private String birthTimeAccuracy;

    // TODO: Add JPA annotations and getters/setters
}
