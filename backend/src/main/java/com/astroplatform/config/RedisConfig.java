package com.astroplatform.config;

import org.springframework.context.annotation.Configuration;

/**
 * Redis cache and connection configuration.
 * Manages distributed caching for user tokens, rate limits, and chart calculation caches.
 */
@Configuration
public class RedisConfig {

    // TODO: Configure RedisTemplate<String, Object> with Jackson2JsonRedisSerializer

}
