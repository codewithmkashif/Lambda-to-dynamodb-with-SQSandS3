from decimal import Decimal
import json
import boto3
import csv
import logging

s3 = boto3.client('s3')
dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table('MyFilesTable')

logger = logging.getLogger()
logger.setLevel(logging.INFO)

def lambda_handler(event, context):
    if "Records" not in event:
        logger.error(f"No 'Records' key in event: {event}")
        return {"status": "error", "message": "No Records in event"}

    logger.info(f"Received {len(event['Records'])} SQS messages")

    for record in event['Records']:
        try:
            message = json.loads(record['body'])
            if "Records" not in message:
                logger.warning(f"No 'Records' in SQS message body: {message}")
                continue

            s3_info = message['Records'][0]['s3']
            bucket = s3_info['bucket']['name']
            key = s3_info['object']['key']
            logger.info(f"Processing file: {key} from bucket: {bucket}")

            response = s3.get_object(Bucket=bucket, Key=key)
            content = response['Body'].read().decode('utf-8')

            reader = csv.DictReader(content.splitlines())
            with table.batch_writer() as batch:
                for row in reader:
                    batch.put_item(Item={
                        "FileName": key,
                        "Date": row["date"],
                        "Open": Decimal(row["open"]),
                        "Close": Decimal(row["close"]),
                        "High": Decimal(row["high"]),
                        "Low": Decimal(row["low"]),
                        "Volume": int(row["volume"])
                    })

            logger.info(f"Processed file {key} and stored data in DynamoDB.")

        except Exception as e:
            logger.error(f"Error processing record: {e}", exc_info=True)

    return {"status": "success"}
