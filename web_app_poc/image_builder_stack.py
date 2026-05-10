from constructs import Construct
import aws_cdk as cdk
from aws_cdk import (
    Duration,
    Stack,
    Tags as tags,
    aws_imagebuilder as imagebuilder,
    aws_iam as iam,
    aws_ssm as ssm,
    aws_lambda as _lambda,
    aws_events as events,
    aws_events_targets as targets
)


class ImageBuilderStack(Stack):

    def __init__(self, scope: Construct, construct_id: str, platform_stack, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)
        # Create IAM Role for Image Builder temporary instances
        self.image_builder_role = iam.Role(
            self,
            "ImageBuilderRole",
            assumed_by=iam.ServicePrincipal("ec2.amazonaws.com"),
            managed_policies=[
                iam.ManagedPolicy.from_aws_managed_policy_name("AmazonSSMManagedInstanceCore"),
                iam.ManagedPolicy.from_aws_managed_policy_name("Ec2ImageBuilderCrossAccountDistributionAccess"),
                iam.ManagedPolicy.from_aws_managed_policy_name("EC2InstanceProfileForImageBuilder")
            ]
        )
        # Grant permissions to decrypt AMIs encrypted with the WebAppPocKMSKey
        self.image_builder_role.add_to_policy(iam.PolicyStatement(
            actions=["kms:Decrypt"],
            resources=[platform_stack.key.key_arn]
        ))

    



