from constructs import Construct
import aws_cdk as cdk
from aws_cdk import (
    Duration,
    Stack,
    Tags as tags,
    aws_route53 as route53,
    aws_certificatemanager as acm,
    aws_ec2 as ec2,
    aws_iam as iam,
    aws_kms as kms,
    aws_sns as sns,
    aws_sns_subscriptions as subs,
    aws_backup as backup,
    aws_ssm as ssm,
)


class PlatformStack(Stack):

    def __init__(self, scope: Construct, construct_id: str, env, **kwargs) -> None:
        super().__init__(scope, construct_id, env=env, **kwargs)
        self.hosted_zone = route53.HostedZone.from_lookup(
            self, "HostedZone", domain_name="crawfordhost.com"
        )
        self.vpc = ec2.Vpc(
            self,
            "MainVPC",
            max_azs=2,
            ip_addresses=ec2.IpAddresses.cidr("10.0.0.0/16"),
            subnet_configuration=[
                ec2.SubnetConfiguration(
                    name="PublicSubnet", subnet_type=ec2.SubnetType.PUBLIC, cidr_mask=24
                ),
                ec2.SubnetConfiguration(
                    name="PrivateSubnet",
                    subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS,
                    cidr_mask=24,
                ),
            ],
        )
        self.vpc.add_gateway_endpoint(
            "DynamoDBEndpoint", service=ec2.GatewayVpcEndpointAwsService.DYNAMODB
        )
        self.certificate = acm.Certificate(
            self,
            "WebsiteCertificate",
            domain_name="crawfordhost.com",
            subject_alternative_names=["*.crawfordhost.com"],
            validation=acm.CertificateValidation.from_dns(self.hosted_zone),
        )
        self.iam_role = iam.Role(
            self,
            "EC2InstanceRole",
            assumed_by=iam.ServicePrincipal("ec2.amazonaws.com"), # type: ignore
            managed_policies=[
                iam.ManagedPolicy.from_aws_managed_policy_name(
                    "AmazonSSMManagedInstanceCore"
                ),
                iam.ManagedPolicy.from_aws_managed_policy_name(
                    "AmazonDynamoDBFullAccess_v2"
                ),
                iam.ManagedPolicy.from_aws_managed_policy_name(
                    "CloudWatchAgentServerPolicy"
                ),
            ],
        )
        # self.key = kms.Key(
        #     self,
        #     "WebAppPocKMSKey",
        #     enable_key_rotation=True,
        #     description="KMS key for WebAppPoc project"
        # )
        # self.key.grant_encrypt_decrypt(iam.ServicePrincipal("autoscaling.amazonaws.com"))
        self.key = kms.Key(
            self,
            "WebAppPocKMSKey",
            alias="alias/WebAppPocKMSKey",
            enable_key_rotation=True,
            description="KMS key for WebAppPoc project",
            removal_policy=cdk.RemovalPolicy.DESTROY,
            pending_window=cdk.Duration.days(7),
            policy=iam.PolicyDocument(
                statements=[
                    iam.PolicyStatement(
                        principals=[iam.AccountRootPrincipal()], # type: ignore
                        actions=["kms:*"],
                        resources=["*"],
                    ),
                    iam.PolicyStatement(
                        principals=[
                            iam.ArnPrincipal( # type: ignore
                                f"arn:aws:iam::{self.account}:role/aws-service-role/autoscaling.amazonaws.com/AWSServiceRoleForAutoScaling"
                            )
                        ],
                        actions=[
                            "kms:Encrypt",
                            "kms:Decrypt",
                            "kms:ReEncrypt*",
                            "kms:GenerateDataKey*",
                            "kms:DescribeKey",
                        ],
                        resources=["*"],
                    ),
                    iam.PolicyStatement(
                        principals=[
                            iam.ArnPrincipal( # type: ignore
                                f"arn:aws:iam::{self.account}:role/aws-service-role/autoscaling.amazonaws.com/AWSServiceRoleForAutoScaling"
                            )
                        ],
                        actions=["kms:CreateGrant"],
                        resources=["*"],
                        conditions={"Bool": {"kms:GrantIsForAWSResource": "true"}},
                    )
                    # iam.PolicyStatement(
                    #     principals=[iam.ServicePrincipal("autoscaling.amazonaws.com")],
                    #     actions=[
                    #         "kms:Encrypt",
                    #         "kms:Decrypt",
                    #         "kms:ReEncrypt*",
                    #         "kms:GenerateDataKey*",
                    #         "kms:DescribeKey",
                    #         "kms:CreateGrant",
                    #     ],
                    #     resources=["*"],
                    # )
                ]
            ),
        )
        self.key.grant_encrypt_decrypt(self.iam_role)

        self.sns_topic = sns.Topic(
            self,
            "WebAppPocAlertsTopic",
            display_name="WebAppPoc Alerts",
            topic_name="web-app-poc-alerts",
            master_key=self.key, # type: ignore
        )
        self.sns_topic.add_subscription(subs.EmailSubscription("test@gmail.com")) # type: ignore
        self.backup_vault = backup.BackupVault(
            self,
            "WebAppPocBackupVault",
            backup_vault_name="web-app-poc-backup-vault",
            encryption_key=self.key,
        )
        self.web_server_sg = ec2.SecurityGroup(
            self,
            "WebServerSG",
            security_group_name="WebServerSG",
            description="Security group for web servers under Auto Scaling Group",
            vpc=self.vpc,
        )
        self.jumpbox_sg = ec2.SecurityGroup(
            self,
            "JumpboxSG",
            security_group_name="JumpboxSG",
            description="Security group for jumpbox EC2",
            vpc=self.vpc,
        )
        self.alb_sg = ec2.SecurityGroup(
            self,
            "ALBSG",
            security_group_name="ALBSG",
            description="Security group for ASG ALB",
            vpc=self.vpc,
            allow_all_outbound=False,
        )
        self.alb_sg.add_ingress_rule(
            ec2.Peer.any_ipv4(), ec2.Port.tcp(80), "Allow HTTP traffic from anywhere"
        )
        self.alb_sg.add_ingress_rule(
            ec2.Peer.any_ipv4(), ec2.Port.tcp(443), "Allow HTTPS traffic from anywhere"
        )
        self.alb_sg.add_egress_rule(
            self.web_server_sg, ec2.Port.tcp(443), "Allow HTTPS traffic to web servers"
        )
        self.web_server_sg.add_ingress_rule(
            self.alb_sg, ec2.Port.tcp(443), "Allow HTTPS traffic from ALB"
        )
        self.web_server_sg.add_ingress_rule(
            self.jumpbox_sg, ec2.Port.tcp(22), "Allow SSH traffic from jumpbox"
        )
        self.web_server_sg.add_ingress_rule(
            self.jumpbox_sg, ec2.Port.tcp(80), "Allow HTTP traffic from jumpbox"
        )
        self.web_server_sg.add_ingress_rule(
            self.jumpbox_sg, ec2.Port.tcp(443), "Allow HTTPS traffic from jumpbox"
        )
        self.web_server_sg.add_ingress_rule(
            self.jumpbox_sg, ec2.Port.icmp_ping(), "Allow PING from jumpbox"
        )
        ssm.CfnAssociation(
            self,
            "PatchManagerAssociation",
            name="AWS-RunPatchBaseline",
            parameters={"Operation": ["Install"]},
            targets=[
                ssm.CfnAssociation.TargetProperty(key="tag:SSMPatch", values=["Yes"])
            ],
            schedule_expression="cron(0 18 ? * WED#2 *)",
        )
        self.cw_config = ssm.StringParameter(
            self,
            "CloudWatchConfigParameter",
            parameter_name="/web-app-poc/CloudWatchConfigParameter",
            string_value="""{
  "agent": {
    "metrics_collection_interval": 60,
    "run_as_user": "cwagent",
    "region": "ap-southeast-2",
    "usage_metadata": [
      {
        "ObservabilitySolution": "ec2_health"
      }
    ]
  },
  "metrics": {
    "namespace": "CWAgent",
    "append_dimensions": {
      "InstanceId": "${aws:InstanceId}",
      "InstanceType": "${aws:InstanceType}",
      "ImageId": "${aws:ImageId}",
      "AutoScalingGroupName": "${aws:AutoScalingGroupName}"
    },
    "aggregation_dimensions": [
      [
        "InstanceId"
      ]
    ],
    "metrics_collected": {
      "mem": {
        "measurement": [
          "mem_available_percent",
          "mem_used_percent"
        ]
      },
      "disk": {
        "measurement": [
          "disk_free",
          "disk_used_percent"
        ],
        "drop_device": true
      },
      "diskio": {
        "measurement": [
          "diskio_io_time"
        ]
      },
      "swap": {
        "measurement": [
          "swap_used_percent"
        ]
      },
      "netstat": {
        "measurement": [
          "netstat_tcp_established",
          "netstat_tcp_time_wait"
        ]
      },
      "processes": {
        "measurement": [
          "processes_running",
          "processes_total"
        ]
      },
      "ethtool": {
        "metrics_include": [
          "bw_in_allowance_exceeded",
          "bw_out_allowance_exceeded",
          "conntrack_allowance_exceeded",
          "linklocal_allowance_exceeded",
          "pps_allowance_exceeded"
        ]
      },
      "ebs": {
        "measurement": [
          "ebs_read_ops",
          "ebs_write_ops",
          "volume_queue_length"
        ]
      }
    }
  }
}
""",
        )

        tags.of(self).add("Sprint", "DOETraining")
        tags.of(self).add("CreatedBy", "CDKDeployer")
        tags.of(self).add("Purpose", "WebAppPoc")
