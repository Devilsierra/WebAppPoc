from constructs import Construct
import aws_cdk as cdk
from aws_cdk import (
    Duration,
    Stack,
    Tags as tags,
    aws_ec2 as ec2,
    aws_wafv2 as wafv2
)

class CostlyResourcesStack(Stack):

    def __init__(self, scope: Construct, construct_id: str, platform_stack, env, **kwargs) -> None:
        super().__init__(scope, construct_id, env=env, **kwargs)
        self.waf = wafv2.CfnWebACL(self, "WebAppPocWebACL",
            name="WebAppPocWebACL",
            default_action=wafv2.CfnWebACL.DefaultActionProperty(
                allow={}
            ),
            scope="REGIONAL",
            visibility_config=wafv2.CfnWebACL.VisibilityConfigProperty(
                cloud_watch_metrics_enabled=True,
                metric_name="webACL",
                sampled_requests_enabled=True
            ),
            rules=[
                wafv2.CfnWebACL.RuleProperty(
                    name="AWS-AWSManagedRulesCommonRuleSet",
                    priority=1,
                    override_action=wafv2.CfnWebACL.OverrideActionProperty(
                        none={}
                    ),
                    statement=wafv2.CfnWebACL.StatementProperty(
                        managed_rule_group_statement=wafv2.CfnWebACL.ManagedRuleGroupStatementProperty(
                            name="AWSManagedRulesCommonRuleSet",
                            vendor_name="AWS"
                        )
                    ),
                    visibility_config=wafv2.CfnWebACL.VisibilityConfigProperty(
                        cloud_watch_metrics_enabled=True,
                        metric_name="AWSManagedRulesCommonRuleSet",
                        sampled_requests_enabled=True
                    )
                )
            ]
        )
        # TODO: Move to L2 construct in platform stack. Not done initially for cost reasons.
        self.nat_gateway = ec2.CfnNatGateway(
            self,
            "WebAppPocNatGateway",
            allocation_id=ec2.CfnEIP(self, "WebAppPocEIP").attr_allocation_id,
            availability_mode="zonal",
            subnet_id=platform_stack.vpc.public_subnets[0].subnet_id,
            # vpc_id=platform_stack.vpc.vpc_id,
            private_ip_address=None,
            tags=[cdk.CfnTag(key="Name", value="WebAppPocNatGateway")],
            connectivity_type="public"
        )
        self.jumpbox = ec2.Instance(self, "WebAppPocJumpbox",
            instance_type=ec2.InstanceType("t3.micro"),
            machine_image=ec2.MachineImage.latest_amazon_linux2023(),
            vpc=platform_stack.vpc,
            vpc_subnets=ec2.SubnetSelection(subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS),
            # key_name="WebAppPocKeyPair", #TODO: Potentially move to "key_pair" variable, investigation required. 
            role=platform_stack.iam_role,
            instance_name="WebAppPocJumpbox",
            security_group=platform_stack.jumpbox_sg,
            block_devices=[
                ec2.BlockDevice(
                    device_name="/dev/xvda",
                    volume=ec2.BlockDeviceVolume.ebs(
                        30,
                        encrypted=True,
                        volume_type=ec2.EbsDeviceVolumeType.GP3,
                        delete_on_termination=True,
                        kms_key=platform_stack.key
                    )
                )
            ]
        )
        tags.of(self.jumpbox).add("SSMPatch", "Yes"),

        tags.of(self).add("Sprint", "DOETraining")
        tags.of(self).add("CreatedBy", "CDKDeployer")
        tags.of(self).add("Purpose", "WebAppPoc")
