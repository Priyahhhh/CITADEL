package com.citadel.payment_service.exception;

public class ExternalResourceNotFoundException extends RuntimeException {
    public ExternalResourceNotFoundException(String message) {
        super(message);
    }
}
