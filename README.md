
# Welcome to a basic Web Application project in CDK Python. 

# GitHub repository: Devilsierra/WebAppPoc

This application consists of 5 stacks: 

PlatformStack - Base objects used across other stacks (Route 53, VPC, ACM, IAM, KMS, SNS, SGs, SSM, Backup Vault)

ImageBuilderStack - Image Builder pipelines to construct an AMI which downloads & builds the mock website from a sample template site. 

DatabaseStack - DyanomoDB table (with backup plan) to connect to web servers and capture IP connection logs. # not currently functional

CostlyResourcesStack - Resources which should be persistent, but are more expensive (jumpbox, WAF, NAT Gateways)

WebsiteStack - Web server & website itself (ASG, ALB, alarms, A & CNAME records)

Deployment process: 
1. Create Route 53 Hosted Zone manually in AWS. 
2. Update from_lookup of hosted_zone in platform_stack.py
3. Deploy PlatformStack
4. Run CLI command to change AWSServiceRoleForAutoScaling (req. for step #9)
5. Deploy ImageBuilderStack
6. Run Image Builder + Manually update the SSM Parameter (req. for step #8)
7. Deploy DatabaseStack
8. Deploy CostlyResourcesStack
9. Deploy WebsiteStack

AWSServiceRoleForAutoScaling update CLI:

aws kms create-grant \
  --key-id <your-new-kms-key-arn> \
  --grantee-principal arn:aws:iam::501517501319:role/aws-service-role/autoscaling.amazonaws.com/AWSServiceRoleForAutoScaling \
  --operations Encrypt Decrypt ReEncryptFrom ReEncryptTo GenerateDataKey GenerateDataKeyWithoutPlaintext DescribeKey CreateGrant


# The total running list of services being imported are listed below. The relevant ones can be used in each stack. 
from aws_cdk import (
    Duration,
    Stack,
    from aws_cdk import Tags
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
    aws_events as events,
    aws_events_targets as targets
)


# TODO: 
Outline tags in README
Move AWSServiceRoleForAutoScaling fix to custom resource in CDK


# Notes from initial template: 

The `cdk.json` file tells the CDK Toolkit how to execute your app.

This project is set up like a standard Python project.  The initialization process also creates
a virtualenv within this project, stored under the .venv directory.  To create the virtualenv
it assumes that there is a `python3` executable in your path with access to the `venv` package.
If for any reason the automatic creation of the virtualenv fails, you can create the virtualenv
manually once the init process completes.

To manually create a virtualenv on MacOS and Linux:

```
$ python -m venv .venv
```

After the init process completes and the virtualenv is created, you can use the following
step to activate your virtualenv.

```
$ source .venv/bin/activate
```

If you are a Windows platform, you would activate the virtualenv like this:

```
% .venv\Scripts\activate.bat
```

Once the virtualenv is activated, you can install the required dependencies.

```
$ pip install -r requirements.txt
```

At this point you can now synthesize the CloudFormation template for this code.

```
$ cdk synth
```

You can now begin exploring the source code, contained in the hello directory.
There is also a very trivial test included that can be run like this:

```
$ pytest
```

To add additional dependencies, for example other CDK libraries, just add to
your requirements.txt file and rerun the `pip install -r requirements.txt`
command.

## Useful commands

 * `cdk ls`          list all stacks in the app
 * `cdk synth`       emits the synthesized CloudFormation template
 * `cdk deploy`      deploy this stack to your default AWS account/region
 * `cdk diff`        compare deployed stack with current state
 * `cdk docs`        open CDK documentation
