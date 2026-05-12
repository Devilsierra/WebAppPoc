from constructs import Construct
import aws_cdk as cdk
from aws_cdk import (
    Duration,
    Stack,
    Tags as tags,
    aws_backup as backup,
    aws_dynamodb as dynamodb
)


class DatabaseStack(Stack):

    def __init__(self, scope: Construct, construct_id: str, platform_stack, env, **kwargs) -> None:
        super().__init__(scope, construct_id, env=env, **kwargs)

        self.table = dynamodb.Table(
            self,
            "WebAppTable",
            partition_key=dynamodb.Attribute(
                name="ip_address",
                type=dynamodb.AttributeType.STRING
            ),
            sort_key=dynamodb.Attribute(
                name="timestamp",
                type=dynamodb.AttributeType.NUMBER
            ),
            encryption=dynamodb.TableEncryption.CUSTOMER_MANAGED,
            encryption_key=platform_stack.key,
            removal_policy=cdk.RemovalPolicy.DESTROY,   
            time_to_live_attribute="ttl",
        )
        backup_plan = backup.BackupPlan(self,"WebAppPocBackupPlan",
            backup_plan_name="WebAppPocBackupPlan",
            backup_vault=platform_stack.backup_vault
        )
        backup_plan.add_rule(backup.BackupPlanRule.daily(
            backup_vault=platform_stack.backup_vault
        ))
        backup_plan.apply_removal_policy(cdk.RemovalPolicy.DESTROY)
        backup_plan.add_selection("BackupSelection", resources=[
            backup.BackupResource.from_dynamo_db_table(self.table)
        ])

        tags.of(self).add("Sprint", "DOETraining")
        tags.of(self).add("CreatedBy", "CDKDeployer")
        tags.of(self).add("Purpose", "WebAppPoc")

