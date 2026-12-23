package com.citadel.payment_service.service;

import com.citadel.payment_service.exception.ExternalResourceNotFoundException;
import com.citadel.payment_service.exception.ExternalServiceUnavailableException;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;
import org.springframework.web.client.HttpClientErrorException;
import org.springframework.web.client.ResourceAccessException;

@Service
public class ExternalServiceClient {

    private final RestClient restClient;

    @Value("${services.order.url:http://localhost:8083}")
    private String orderServiceUrl;

    public ExternalServiceClient(RestClient restClient) {
        this.restClient = restClient;
    }

    public void checkOrder(Long orderId) {
        try {
            restClient.get()
                    .uri(orderServiceUrl + "/api/orders/{id}", orderId)
                    .retrieve()
                    .toBodilessEntity();
        } catch (HttpClientErrorException.NotFound e) {
            throw new ExternalResourceNotFoundException(
                    "Order not found. Order ID: " + orderId
            );
        } catch (ResourceAccessException e) {
            throw new ExternalServiceUnavailableException(
                    "Order Service is unavailable."
            );
        } catch (RestClientException e) {
            throw new ExternalServiceUnavailableException(
                    "Unable to communicate with Order Service."
            );
        }
    }
}
