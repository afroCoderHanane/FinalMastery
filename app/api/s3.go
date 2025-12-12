package main

import (
	"bytes"
	"fmt"
	"os"

	"github.com/aws/aws-sdk-go/aws"
	"github.com/aws/aws-sdk-go/aws/credentials"
	"github.com/aws/aws-sdk-go/aws/session"
	"github.com/aws/aws-sdk-go/service/s3"
)

var S3Client *s3.S3
var BucketName string

func InitS3() {
	BucketName = os.Getenv("S3_BUCKET")
	if BucketName == "" {
		BucketName = "test-bucket"
	}

	endpoint := os.Getenv("AWS_ENDPOINT_URL")
	region := os.Getenv("AWS_REGION")
	if region == "" {
		region = "us-east-1"
	}

	config := &aws.Config{
		Region: aws.String(region),
	}

	// If running in LocalStack, set endpoint and force path style
	if endpoint != "" {
		config.Endpoint = aws.String(endpoint)
		config.S3ForcePathStyle = aws.Bool(true)
		config.Credentials = credentials.NewStaticCredentials("test", "test", "")
	}

	sess := session.Must(session.NewSession(config))
	S3Client = s3.New(sess)

	fmt.Printf("S3 Client initialized for bucket: %s\n", BucketName)
}

func UploadReceipt(orderID string, data []byte) error {
	_, err := S3Client.PutObject(&s3.PutObjectInput{
		Bucket: aws.String(BucketName),
		Key:    aws.String(orderID + ".json"),
		Body:   bytes.NewReader(data),
	})
	return err
}
