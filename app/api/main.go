package main

import (
	"log"
	"os"

	"github.com/gofiber/fiber/v2"
	"github.com/gofiber/fiber/v2/middleware/logger"
)

func main() {
	// Initialize Redis connection
	InitRedis()
	// Initialize S3 connection
	InitS3()

	app := fiber.New()
	app.Use(logger.New())

	app.Post("/order", PlaceOrderHandler)
	app.Get("/order/:orderID", GetOrderHandler)

	port := os.Getenv("PORT")
	if port == "" {
		port = "8080"
	}

	log.Fatal(app.Listen(":" + port))
}
