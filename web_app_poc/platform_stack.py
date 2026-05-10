from constructs import Construct
import aws_cdk as cdk
from aws_cdk import (
    Duration,
    Stack,
    Tags as tags,
    aws_certificatemanager as acm,
    aws_ec2 as ec2,
    aws_iam as iam,
    aws_kms as kms,
    aws_sns as sns,
    aws_sns_subscriptions as subs,
    aws_backup as backup,
    aws_ssm as ssm,
    aws_route53 as route53,
    aws_route53_targets as route53_targets
)


class PlatformStack(Stack):

    def __init__(self, scope: Construct, construct_id: str, hosted_zone, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        vpc = ec2.Vpc(
            self,
            "MainVPC",
            max_azs=2, 
            ip_addresses=ec2.IpAddresses.cidr("10.0.0.0/16"),
            subnet_configuration=[
                ec2.SubnetConfiguration(
                    name="PublicSubnet",
                    subnet_type=ec2.SubnetType.PUBLIC,
                    cidr_mask=24
                ),
                ec2.SubnetConfiguration(
                    name="PrivateSubnet",
                    subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS,
                    cidr_mask=24
                )
            ]
        )
        vpc.add_gateway_endpoint("DynamoDBEndpoint", service=ec2.GatewayVpcEndpointAwsService.DYNAMODB)
        certificate = acm.Certificate(
            self,
            "WebsiteCertificate",
            domain_name="crawfordhost.com",
            subject_alternative_names=["*.crawfordhost.com"],
            validation=acm.CertificateValidation.from_dns(hosted_zone)
        )
        iamRole = iam.Role(
            self,
            "EC2InstanceRole",
            assumed_by=iam.ServicePrincipal("ec2.amazonaws.com"),
            managed_policies=[
                iam.ManagedPolicy.from_aws_managed_policy_name("AmazonSSMManagedInstanceCore"),
                iam.ManagedPolicy.from_aws_managed_policy_name("AmazonDynamoDBFullAccess_v2"),
                iam.ManagedPolicy.from_aws_managed_policy_name("CloudWatchAgentServerPolicy")
            ]
        )
        key = kms.Key(
            self,
            "WebsiteDataKey",
            enable_key_rotation=True,
            description="KMS key for WebAppPoc project"
        )
        sns_topic = sns.Topic(
            self,
            "WebAppPocAlertsTopic",
            display_name="WebAppPoc Alerts",
            topic_name="web-app-poc-alerts"
        )
        sns_topic.add_subscription(subs.EmailSubscription("test@gmail.com"))
        backup_vault = backup.BackupVault(
            self,
            "WebAppPocBackupVault",
            backup_vault_name="web-app-poc-backup-vault",
            encryption_key=key
        )
        web_server_sg = ec2.SecurityGroup(
            self,
            "WebServerSG",
            security_group_name="WebServerSG",
            description="Security group for web servers under Auto Scaling Group",
            vpc=vpc
        )
        jumpbox_sg = ec2.SecurityGroup(
            self,
            "JumpboxSG",
            security_group_name="JumpboxSG",
            description="Security group for jumpbox EC2",
            vpc=vpc
        )
        alb_sg = ec2.SecurityGroup(
            self,
            "ALBSG",
            security_group_name="ALBSG",
            description="Security group for ASG ALB",
            vpc=vpc,
            allow_all_outbound=False
        )
        alb_sg.add_ingress_rule(ec2.Peer.any_ipv4(), ec2.Port.tcp(80), "Allow HTTP traffic from anywhere")
        alb_sg.add_ingress_rule(ec2.Peer.any_ipv4(), ec2.Port.tcp(443), "Allow HTTPS traffic from anywhere")
        alb_sg.add_egress_rule(web_server_sg, ec2.Port.tcp(443), "Allow HTTPS traffic to web servers")
        web_server_sg.add_ingress_rule(alb_sg, ec2.Port.tcp(443), "Allow HTTPS traffic from ALB")
        web_server_sg.add_ingress_rule(jumpbox_sg, ec2.Port.tcp(22), "Allow SSH traffic from jumpbox")
        web_server_sg.add_ingress_rule(jumpbox_sg, ec2.Port.tcp(80), "Allow HTTP traffic from jumpbox")
        web_server_sg.add_ingress_rule(jumpbox_sg, ec2.Port.tcp(443), "Allow HTTPS traffic from jumpbox")
        web_server_sg.add_ingress_rule(jumpbox_sg, ec2.Port.icmp_ping(), "Allow PING from jumpbox")

        tags.of(self).add("Sprint", "DOETraining")
        tags.of(self).add("CreatedBy", "CDKDeployer")
        tags.of(self).add("Purpose", "WebAppPoc")
        tags.of(self).add("Stack", "website_stack")