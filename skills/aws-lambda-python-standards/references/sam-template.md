# SAM template reference

Start from this skeleton and adapt the resources. Keep every line marked `# required`.

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31
Description: <service_name> - <one line purpose>

Globals:
  Function:
    Runtime: python3.12          # required
    Architectures: [arm64]       # required
    Tracing: Active              # required
    Timeout: 10                  # required: set explicitly
    MemorySize: 256
    Environment:
      Variables:
        POWERTOOLS_SERVICE_NAME: <service_name>   # required: matches src/<service_name>
        LOG_LEVEL: INFO                           # required

Resources:
  OrdersFunction:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri: src/
      Handler: <service_name>.handler.handler
      Environment:
        Variables:
          TABLE_NAME: !Ref OrdersTable
      Policies:
        - DynamoDBReadPolicy:                # least privilege, scoped to one table
            TableName: !Ref OrdersTable
      Events:
        GetOrder:
          Type: Api
          Properties:
            Path: /orders/{order_id}
            Method: get

  OrdersFunctionLogGroup:                     # required: one per function
    Type: AWS::Logs::LogGroup
    Properties:
      LogGroupName: !Sub /aws/lambda/${OrdersFunction}
      RetentionInDays: 30                     # required

  OrdersTable:
    Type: AWS::Serverless::SimpleTable
```

## SQS event source

```yaml
      Events:
        Payments:
          Type: SQS
          Properties:
            Queue: !GetAtt PaymentsQueue.Arn
            BatchSize: 10
            FunctionResponseTypes: [ReportBatchItemFailures]   # required for SQS
```

Pair it with `SQSPollerPolicy: {QueueName: !GetAtt PaymentsQueue.QueueName}`.

## S3 event source

```yaml
      Events:
        Upload:
          Type: S3
          Properties:
            Bucket: !Ref InputBucket
            Events: s3:ObjectCreated:*
```

Grant `S3ReadPolicy` and `S3CrudPolicy` scoped with `BucketName: !Ref InputBucket`. Never use `Resource: "*"`.
The bucket must be defined in the same template for an S3 event source.
