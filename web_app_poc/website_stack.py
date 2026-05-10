from constructs import Construct
from aws_cdk import (
    Duration,
    Stack,
    aws_iam as iam,
    aws_route53 as route53,
    aws_route53_targets as route53_targets,
    aws_certificatemanager as acm,
    aws_elasticloadbalancingv2 as elbv2,
    aws_elasticloadbalancingv2_targets as elbv2_targets,
    aws_autoscaling as asg,
    aws_backup as backup,
    aws_cloudwatch as cloudwatch,
    aws_cloudwatch_actions as cw_actions,
    aws_dynamodb as dynamodb,
    aws_imagebuilder as imagebuilder,
    aws_ec2 as ec2,
    aws_kms as kms,
    aws_lambda as _lambda,
    aws_sns as sns,
    aws_sns_subscriptions as subs,
    aws_ssm as ssm,
    aws_wafv2 as wafv2,
)


class WebAppPocStack(Stack):

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # queue = sqs.Queue(
        #     self, "WebAppPocQueue",
        #     visibility_timeout=Duration.seconds(300),
        # )

        topic = sns.Topic(
            self, "WebAppPocTopic"
            
        )

        # topic.add_subscription(subs.SqsSubscription(queue))
