package com.citadel.payment_service.service;

import com.citadel.payment_service.enums.PaymentStatus;
import com.citadel.payment_service.exception.PaymentNotFoundException;
import com.citadel.payment_service.model.Payment;
import com.citadel.payment_service.repository.PaymentRepository;

import org.springframework.stereotype.Service;

import java.time.LocalDateTime;
import java.util.List;

@Service
public class PaymentService {

    private final PaymentRepository paymentRepository;
    private final ExternalServiceClient externalServiceClient;

    public PaymentService(
            PaymentRepository paymentRepository,
            ExternalServiceClient externalServiceClient) {
        this.paymentRepository = paymentRepository;
        this.externalServiceClient = externalServiceClient;
    }

    public List<Payment> getAllPayments() {
        return paymentRepository.findAll();
    }

    public Payment getPaymentById(Long id) {
        return paymentRepository.findById(id)
                .orElseThrow(() -> new PaymentNotFoundException(id));
    }

    public Payment createPayment(Payment payment) {

        externalServiceClient.checkOrder(payment.getOrderId());

        payment.setId(null);
        payment.setPaymentDate(LocalDateTime.now());

        if (payment.getPaymentStatus() == null) {
            payment.setPaymentStatus(PaymentStatus.PENDING);
        }

        return paymentRepository.save(payment);
    }

    public Payment updatePayment(Long id, Payment updatedPayment) {
        Payment payment = getPaymentById(id);

        payment.setOrderId(updatedPayment.getOrderId());
        payment.setAmount(updatedPayment.getAmount());
        payment.setPaymentMethod(updatedPayment.getPaymentMethod());
        payment.setPaymentStatus(updatedPayment.getPaymentStatus());

        return paymentRepository.save(payment);
    }

    public void deletePayment(Long id) {
        Payment payment = getPaymentById(id);
        paymentRepository.delete(payment);
    }
}
