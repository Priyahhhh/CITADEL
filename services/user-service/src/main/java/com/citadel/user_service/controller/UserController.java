
package com.citadel.user_service.controller;
import jakarta.validation.Valid;
import com.citadel.user_service.model.User;
import com.citadel.user_service.service.UserService;

import jakarta.validation.Valid;

import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;

@RestController
@RequestMapping("/api/users")
public class UserController {

    private final UserService userService;

    public UserController(UserService userService) {
        this.userService = userService;
    }

    @GetMapping
    public List<User> getUsers() {
        return userService.getAllUsers();
    }

    @PostMapping
public User createUser(@Valid @RequestBody User user) {
    return userService.createUser(user);
}

    @GetMapping("/{id}")
    public User getUserById(@PathVariable Long id) {
    return userService.getUserById(id);
    }
    
    @PutMapping("/{id}")
public User updateUser(
        @PathVariable Long id,
        @Valid @RequestBody User user) {

    return userService.updateUser(id, user);
}
    @DeleteMapping("/{id}")
public String deleteUser(@PathVariable Long id) {

    userService.deleteUser(id);

    return "User deleted successfully";
}
}
