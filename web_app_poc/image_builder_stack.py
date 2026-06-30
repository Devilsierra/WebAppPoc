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
    aws_events_targets as targets,
    aws_logs as logs,
    custom_resources as cr,

)


class ImageBuilderStack(Stack):

    def __init__(
        self, scope: Construct, construct_id: str, platform_stack, env, **kwargs
    ) -> None:
        super().__init__(scope, construct_id, env=env, **kwargs)
        # Create IAM Role for Image Builder temporary instances
        image_builder_role = iam.Role(
            self,
            "ImageBuilderRole",
            assumed_by=iam.ServicePrincipal("ec2.amazonaws.com"), # type: ignore
            managed_policies=[
                iam.ManagedPolicy.from_aws_managed_policy_name(
                    "AmazonSSMManagedInstanceCore"
                ),
                iam.ManagedPolicy.from_aws_managed_policy_name(
                    "Ec2ImageBuilderCrossAccountDistributionAccess"
                ),
                iam.ManagedPolicy.from_aws_managed_policy_name(
                    "EC2InstanceProfileForImageBuilder"
                ),
            ],
        )
        image_builder_instance_profile = iam.CfnInstanceProfile(
            self,
            "ImageBuilderInstanceProfile",
            instance_profile_name="ImageBuilderInstanceProfile",
            roles=[image_builder_role.role_name],
        )
        # Grant permissions to decrypt AMIs encrypted with the WebAppPocKMSKey
        image_builder_role.add_to_policy(
            iam.PolicyStatement(
                actions=["kms:Decrypt", "kms:Encrypt", "kms:GenerateDataKey"],
                resources=[platform_stack.key.key_arn],
            )
        )

        website_build_script = imagebuilder.CfnComponent(
            self,
            "WebsiteBuildScript",
            name="WebsiteBuildScript",
            version="1.0.0",
            platform="Linux",
            data="""schemaVersion: 1.0
phases:
  - name: build
    steps:
      - name: WebiteBuildStep
        action: ExecuteBash
        inputs:
          commands:
            - cd /tmp
            - wget https://html5up.net/hyperspace/download
            - unzip download -d website
            - sudo mkdir -p /var/www/html
            - sudo cp -r website/* /var/www/html/
            - sudo dnf install nginx -y
            - sudo systemctl start nginx
            - sudo systemctl enable nginx
            - sudo chown -R nginx:nginx /var/www/html
            - sudo chmod -R 755 /var/www/html
            - sudo sed -i 's|root         /usr/share/nginx/html;|root         /var/www/html;|' /etc/nginx/nginx.conf
            - sudo systemctl reload nginx
""",
        )
        cw_agent_config_script = imagebuilder.CfnComponent(
            self,
            "CWAgentConfigComponent",
            name="CWAgentConfigComponent",
            version="1.0.0",
            platform="Linux",
            data="""schemaVersion: 1.0
phases:
  - name: build
    steps:
      - name: CWAgentConfigStep
        action: ExecuteBash
        inputs:
          commands:
            - sudo /opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl -a fetch-config -m ec2 -s -c ssm:/web-app-poc/CloudWatchConfigParameter
""",
        )
        image_recipe = imagebuilder.CfnImageRecipe(
            self,
            "WebAppPocImageRecipe",
            name="webapppocimagerecipe", # Lowercase to avoid issues in the event rule resource ARN (image_recipe.attr_name)
            version="1.0.0",
            parent_image="arn:aws:imagebuilder:ap-southeast-2:aws:image/amazon-linux-2023-x86/x.x.x",
            components=[
                imagebuilder.CfnImageRecipe.ComponentConfigurationProperty(
                    component_arn="arn:aws:imagebuilder:ap-southeast-2:aws:component/update-linux/x.x.x"
                ),
                imagebuilder.CfnImageRecipe.ComponentConfigurationProperty(
                    component_arn="arn:aws:imagebuilder:ap-southeast-2:aws:component/amazon-cloudwatch-agent-linux/x.x.x"
                ),
                imagebuilder.CfnImageRecipe.ComponentConfigurationProperty(
                    component_arn=website_build_script.attr_arn
                ),
                imagebuilder.CfnImageRecipe.ComponentConfigurationProperty(
                    component_arn=cw_agent_config_script.attr_arn
                ),
            ],
            block_device_mappings=[
                imagebuilder.CfnImageRecipe.InstanceBlockDeviceMappingProperty(
                    device_name="/dev/xvda",
                    ebs=imagebuilder.CfnImageRecipe.EbsInstanceBlockDeviceSpecificationProperty(
                        volume_size=30,
                        volume_type="gp3",
                        encrypted=True,
                        kms_key_id=platform_stack.key.key_arn,
                    ),
                )
            ],
        )
        image_builder_infrastructure_config = (
            imagebuilder.CfnInfrastructureConfiguration(
                self,
                "WebAppPocInfrastructureConfig",
                name="WebAppPocInfrastructureConfig",
                instance_profile_name=image_builder_instance_profile,
            )
        )
        image_builder_pipeline = imagebuilder.CfnImagePipeline(
            self,
            "WebAppPocImagePipeline",
            name="WebAppPocImagePipeline",
            enhanced_image_metadata_enabled=True,
            image_recipe_arn=image_recipe.attr_arn,
            infrastructure_configuration_arn=image_builder_infrastructure_config.attr_arn,
            schedule=imagebuilder.CfnImagePipeline.ScheduleProperty(
                schedule_expression="cron(0 18 ? * TUE#2 *)",
                pipeline_execution_start_condition="EXPRESSION_MATCH_ONLY",
            ),
        )
        self.ami_id_parameter = ssm.StringParameter(
            self,
            "LatestAmiIdParameter",
            parameter_name="/web-app-poc/LatestAmiId",
            string_value="NO IMAGE BUILT YET",
        )
        log_group = logs.LogGroup(
            self,
            "ImageDistributorLogGroup",
            log_group_name="/aws/lambda/WebAppPocImageDistributorFunction",
            removal_policy=cdk.RemovalPolicy.DESTROY,
            retention=logs.RetentionDays.ONE_WEEK,
        )
        image_distributor_lambda = _lambda.Function(
            self,
            "ImageDistributorFunction",
            function_name="WebAppPocImageDistributorFunction",
            runtime=_lambda.Runtime.PYTHON_3_14,
            handler="index.lambda_handler",
            log_group=log_group,
            code=_lambda.Code.from_inline("""import boto3
import os

def lambda_handler(event, context):
    ssm = boto3.client('ssm')
    imagebuilder = boto3.client('imagebuilder')
    
    image_arn = event['resources'][0]
    image = imagebuilder.get_image(imageBuildVersionArn=image_arn)
    ami_id = image['image']['outputResources']['amis'][0]['image']
    
    parameter_name = os.environ['SSM_PARAMETER_NAME']
    ssm.put_parameter(
        Name=parameter_name,
        Value=ami_id,
        Type='String',
        Overwrite=True
    )
    
    return {
        'statusCode': 200,
        'body': f'AMI ID {ami_id} written to SSM parameter {parameter_name}'
    }
"""),  # TODO: Replace with code that wasn't written by AI.
            timeout=Duration.minutes(5),
            environment={"SSM_PARAMETER_NAME": self.ami_id_parameter.parameter_name},
        )
        image_distributor_lambda.add_to_role_policy(
            iam.PolicyStatement(actions=["ssm:PutParameter"], resources=["*"])
        )
        image_distributor_lambda.add_to_role_policy(
            iam.PolicyStatement(actions=["imagebuilder:GetImage"], resources=["*"])
        )
        event_rule = events.Rule(
            self,
            "ImageBuildCompleteRule",
            rule_name="WebAppPocImageBuildCompleteRule",
            enabled=True,
            event_pattern=events.EventPattern(
                source=["aws.imagebuilder"],
                detail_type=["EC2 Image Builder Image State Change"],
                # resources=[image_builder_pipeline.attr_arn],
                # resources=[f"arn:aws:imagebuilder:{self.region}:{self.account}:image/{image_recipe.attr_name}/*"],
                detail={
                    "state": {"status": ["AVAILABLE"]},
                    # "outputResources": {"amis": {"image": [{"exists": True}]}},
                },
            ),
        )
        cfn_rule = event_rule.node.default_child
        cfn_rule.add_property_override( # type: ignore
            "EventPattern.resources",
            [{"wildcard": f"arn:aws:imagebuilder:{self.region}:{self.account}:image/{image_recipe.name}/*"}]
        )
        event_rule.add_target(targets.LambdaFunction(image_distributor_lambda)) # type: ignore
        cr.AwsCustomResource(
            self,
            "TriggerImageBuilderPipeline",
            on_create=cr.AwsSdkCall(
                service="Imagebuilder",
                action="startImagePipelineExecution",
                parameters={"imagePipelineArn": image_builder_pipeline.attr_arn},
                physical_resource_id=cr.PhysicalResourceId.of(
                    "TriggerImageBuilderPipeline"
                ),
            ),
            policy=cr.AwsCustomResourcePolicy.from_sdk_calls(
                resources=[image_builder_pipeline.attr_arn]
            ),
        )

        tags.of(self).add("Sprint", "DOETraining")
        tags.of(self).add("CreatedBy", "CDKDeployer")
        tags.of(self).add("Purpose", "WebAppPoc")
