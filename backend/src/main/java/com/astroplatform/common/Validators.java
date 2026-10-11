package com.astroplatform.common;

import org.springframework.stereotype.Component;

import java.util.regex.Pattern;

/**
 * Common input validation helper.
 * Validates birth times, coordinates, and format bounds.
 */
@Component
public class Validators {

    private static final Pattern TIME_PATTERN = Pattern.compile("^([01]\\d|2[0-3]):[0-5]\\d(:[0-5]\\d)?$");

    public boolean isValidTime(String time) {
        return time != null && TIME_PATTERN.matcher(time).matches();
    }

    public boolean isValidLatitude(double lat) {
        return lat >= -90.0 && lat <= 90.0;
    }

    public boolean isValidLongitude(double lon) {
        return lon >= -180.0 && lon <= 180.0;
    }
}
