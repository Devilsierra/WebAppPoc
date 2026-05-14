from constructs import Construct
import aws_cdk as cdk
from aws_cdk import (
    Duration,
    Stack,
    Tags as tags,
    aws_ec2 as ec2,
    aws_wafv2 as wafv2,
    aws_route53 as route53,
    aws_route53_targets as route53_targets,
    aws_autoscaling as autoscaling,
    aws_elasticloadbalancingv2 as elbv2,
    aws_cloudwatch as cloudwatch,
    aws_cloudwatch_actions as cw_actions,
    aws_ssm as ssm
)

class WebsiteStack(Stack):

    def __init__(self, scope: Construct, construct_id: str, platform_stack, costly_resources_stack, env, **kwargs) -> None:
        super().__init__(scope, construct_id, env=env, **kwargs)

        autoscaling_group = autoscaling.AutoScalingGroup(self, "WebAppPocASG",
            vpc=platform_stack.vpc,
            instance_type=ec2.InstanceType("t3.micro"),
            machine_image=ec2.MachineImage.from_ssm_parameter("/web-app-poc/LatestAmiId"),
            # Direct variable reference approach included for reference below, but approach used was to query SSM Parameter as above. 
            # machine_image=ec2.MachineImage.from_ssm_parameter(image_builder_stack.ami_id_parameter.parameter_name), 
            min_capacity=1,
            max_capacity=2,
            desired_capacity=1,
            vpc_subnets=ec2.SubnetSelection(subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS),
            security_group=platform_stack.web_server_sg,
            role=platform_stack.iam_role,
            #TODO: Add Scaling Rule
        )
        alb = elbv2.ApplicationLoadBalancer(self, "WebAppPocALB",
            vpc=platform_stack.vpc,
            internet_facing=True,
            security_group=platform_stack.alb_sg,
            vpc_subnets=ec2.SubnetSelection(subnet_type=ec2.SubnetType.PUBLIC)
        )
        listener = alb.add_listener(
            "HttpsListener",
            port=443, 
            protocol=elbv2.ApplicationProtocol.HTTPS,
            open=True,
            certificates=[platform_stack.certificate]
        )
        listener.add_targets(
            "AutoScalingGroupTarget",
            port=443,
            targets=[autoscaling_group]
        )
        alb.add_redirect(
            source_port=80,
            source_protocol=elbv2.ApplicationProtocol.HTTP,
            target_port=443,
            target_protocol=elbv2.ApplicationProtocol.HTTPS
        )
        wafv2.CfnWebACLAssociation(self, "WebACLAssociation",
            resource_arn=alb.load_balancer_arn,
            web_acl_arn=costly_resources_stack.waf.attr_arn
        )
        route53.ARecord(self, "WebAppPocARecord",
            zone=platform_stack.hosted_zone,
            record_name="www",
            target=route53.RecordTarget.from_alias(route53_targets.LoadBalancerTarget(alb))
            # albv2_targets.LoadBalancerTarget(alb)
        )
        route53.CnameRecord(self, "WebAppPocCnameRecord",
            zone=platform_stack.hosted_zone,
            record_name="www",
            domain_name=platform_stack.hosted_zone.zone_name
        )
        # CloudWatch Alarms
        # cpu_alarm = cloudwatch.Alarm(self, "WebAppPocCPUAlarm",
        #     metric=autoscaling_group.
        #     threshold=80,
        #     evaluation_periods=3,
        #     datapoints_to_alarm=2,
        #     comparison_operator=cloudwatch.ComparisonOperator.GREATER_THAN_OR_EQUAL_TO_THRESHOLD,
        #     alarm_description="Alarm if CPU utilization exceeds 80% for 3 consecutive periods (with 2 out of 3 datapoints breaching the threshold)."
        # )
        scaling_alarm = cloudwatch.Alarm(self, "WebAppPocScalingAlarm",
            metric=cloudwatch.Metric(
                namespace="AWS/AutoScaling",
                metric_name="GroupInServiceInstances",
                dimensions_map={
                    "AutoScalingGroupName": autoscaling_group.auto_scaling_group_name
                },
            ),
            # autoscaling_group.metric_group_in_service_instances(),
            threshold=2,
            evaluation_periods=1,
            comparison_operator=cloudwatch.ComparisonOperator.GREATER_THAN_THRESHOLD,
            alarm_description="Alarm if the ASG scales up to 2 instances."
        )
        scaling_alarm.add_alarm_action(cw_actions.SnsAction(platform_stack.sns_topic))
        alb_alarm = cloudwatch.Alarm(self, "WebAppPocALBAlarm",
            metric=alb.metric_active_connection_count(),
            threshold=100,
            evaluation_periods=1,
            comparison_operator=cloudwatch.ComparisonOperator.GREATER_THAN_THRESHOLD,
            alarm_description="Alarm if the ALB has more than 100 active connections."
        )
        alb_alarm.add_alarm_action(cw_actions.SnsAction(platform_stack.sns_topic))

        tags.of(self).add("Sprint", "DOETraining")
        tags.of(self).add("CreatedBy", "CDKDeployer")
        tags.of(self).add("Purpose", "WebAppPoc")
