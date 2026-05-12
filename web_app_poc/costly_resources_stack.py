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

        # Jumpbox EC2
        # NAT Gateway
        tags.of(self).add("Sprint", "DOETraining")
        tags.of(self).add("CreatedBy", "CDKDeployer")
        tags.of(self).add("Purpose", "WebAppPoc")
