package com.citadel.order_service.service;

import com.citadel.order_service.exception.ExternalResourceNotFoundException;
import com.citadel.order_service.exception.ExternalServiceUnavailableException;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;
import org.springframework.web.client.HttpClientErrorException;
import org.springframework.web.client.ResourceAccessException;

@Service
public class ExternalServiceClient {

    private final RestClient restClient;

    @Value("${services.user.url:http://localhost:8081}")
    private String userServiceUrl;

    @Value("${services.product.url:http://localhost:8082}")
    private String productServiceUrl;

    public ExternalServiceClient(RestClient restClient) {
        this.restClient = restClient;
    }

    public void checkUser(Long userId) {
        try {
            restClient.get()
                    .uri(userServiceUrl + "/api/users/{id}", userId)
                    .retrieve()
                    .toBodilessEntity();
        } catch (HttpClientErrorException.NotFound e) {
            throw new ExternalResourceNotFoundException(
                    "User not found. User ID: " + userId
            );
        } catch (ResourceAccessException e) {
            throw new ExternalServiceUnavailableException(
                    "User Service is unavailable."
            );
        } catch (RestClientException e) {
            throw new ExternalServiceUnavailableException(
                    "Unable to communicate with User Service."
            );
        }
    }

    public void checkProduct(Long productId) {
        try {
            restClient.get()
                    .uri(productServiceUrl + "/api/products/{id}", productId)
                    .retrieve()
                    .toBodilessEntity();
        } catch (HttpClientErrorException.NotFound e) {
            throw new ExternalResourceNotFoundException(
                    "Product not found. Product ID: " + productId
            );
        } catch (ResourceAccessException e) {
            throw new ExternalServiceUnavailableException(
                    "Product Service is unavailable."
            );
        } catch (RestClientException e) {
            throw new ExternalServiceUnavailableException(
                    "Unable to communicate with Product Service."
            );
        }
    }
}
