package main

import (
	"encoding/json"
	"fmt"
	"time"

	"github.com/gofiber/fiber/v2"
	"github.com/google/uuid"
)

type OrderRequest struct {
	ProductID string `json:"product_id"`
	Quantity  int    `json:"quantity"`
	UserID    string `json:"user_id"`
}

type OrderResponse struct {
	OrderID string `json:"order_id"`
	Status  string `json:"status"`
}

func PlaceOrderHandler(c *fiber.Ctx) error {
	var req OrderRequest
	if err := c.BodyParser(&req); err != nil {
		return c.Status(400).JSON(fiber.Map{"error": "Invalid request body"})
	}

	orderID := uuid.New().String()

	// Store initial order details
	orderData, _ := json.Marshal(req)
	Rdb.HSet(Ctx, "order:"+orderID, "data", orderData, "status", "PENDING")
	Rdb.Expire(Ctx, "order:"+orderID, 1*time.Hour)

	// Upload receipt to S3
	go func() {
		err := UploadReceipt(orderID, orderData)
		if err != nil {
			fmt.Printf("Failed to upload receipt for %s: %v\n", orderID, err)
		}
	}()

	// Push to Redis Queue for processing
	err := Rdb.RPush(Ctx, "order_queue", orderID).Err()
	if err != nil {
		return c.Status(500).JSON(fiber.Map{"error": "Failed to queue order"})
	}

	return c.JSON(OrderResponse{OrderID: orderID, Status: "PENDING"})
}

func GetOrderHandler(c *fiber.Ctx) error {
	orderID := c.Params("orderID")

	status, err := Rdb.HGet(Ctx, "order:"+orderID, "status").Result()
	if err != nil {
		return c.Status(404).JSON(fiber.Map{"error": "Order not found or expired"})
	}

	return c.JSON(fiber.Map{"order_id": orderID, "status": status})
}
