from constructs import Construct
import aws_cdk as cdk
from aws_cdk import (
    Duration,
    Stack,
    Tags as tags,
    aws_ec2 as ec2,
    # aws_wafv2 as wafv2,
    aws_route53 as route53,
    aws_route53_targets as route53_targets,
    aws_autoscaling as autoscaling,
    aws_elasticloadbalancingv2 as elbv2,
    aws_cloudwatch as cloudwatch,
    aws_cloudwatch_actions as cw_actions
)

class WebsiteStack(Stack):

    def __init__(self, scope: Construct, construct_id: str, platform_stack, env, **kwargs) -> None:
        super().__init__(scope, construct_id, env=env, **kwargs)

        # ASG
        # CloudWatch Alarms
        # Launch Template
        # ALB
        # A/ALIAS record
        # CNAME record
        tags.of(self).add("Sprint", "DOETraining")
        tags.of(self).add("CreatedBy", "CDKDeployer")
        tags.of(self).add("Purpose", "WebAppPoc")
