package com.astroplatform.config;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.web.reactive.function.client.WebClient;

/**
 * WebClient configuration.
 * Configures reactive HTTP clients for internal microservice communication (calc-service and ai-service).
 */
@Configuration
public class WebClientConfig {

    // TODO: Add connection timeouts, connection pooling, and circuit breaker metrics

    @Bean
    public WebClient.Builder webClientBuilder() {
        return WebClient.builder();
    }
}
