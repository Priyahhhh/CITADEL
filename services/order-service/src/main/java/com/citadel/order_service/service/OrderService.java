package com.citadel.order_service.service;

import com.citadel.order_service.enums.OrderStatus;
import com.citadel.order_service.exception.OrderNotFoundException;
import com.citadel.order_service.model.Order;
import com.citadel.order_service.repository.OrderRepository;

import org.springframework.stereotype.Service;
import java.time.LocalDateTime;
import java.util.List;

@Service
public class OrderService {

    private final OrderRepository orderRepository;
    private final ExternalServiceClient externalServiceClient;

    public OrderService(
            OrderRepository orderRepository,
            ExternalServiceClient externalServiceClient) {
        this.orderRepository = orderRepository;
        this.externalServiceClient = externalServiceClient;
    }

    public List<Order> getAllOrders() {
        return orderRepository.findAll();
    }

    public Order getOrderById(Long id) {
        return orderRepository.findById(id)
                .orElseThrow(() -> new OrderNotFoundException(id));
    }

    public Order createOrder(Order order) {

        externalServiceClient.checkUser(order.getUserId());
        externalServiceClient.checkProduct(order.getProductId());

        order.setId(null);
        order.setOrderDate(LocalDateTime.now());

        if (order.getOrderStatus() == null) {
            order.setOrderStatus(OrderStatus.PENDING);
        }

        return orderRepository.save(order);
    }

    public Order updateOrder(Long id, Order updatedOrder) {
        Order order = getOrderById(id);

        order.setUserId(updatedOrder.getUserId());
        order.setProductId(updatedOrder.getProductId());
        order.setQuantity(updatedOrder.getQuantity());
        order.setTotalAmount(updatedOrder.getTotalAmount());
        order.setOrderStatus(updatedOrder.getOrderStatus());

        return orderRepository.save(order);
    }

    public void deleteOrder(Long id) {
        Order order = getOrderById(id);
        orderRepository.delete(order);
    }
}
