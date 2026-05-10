#!/usr/bin/env python3

import aws_cdk as cdk
from aws_cdk import (
    aws_route53 as route53,
    aws_route53_targets as route53_targets
)
from web_app_poc.platform_stack import PlatformStack
from web_app_poc.image_builder_stack import ImageBuilderStack
from web_app_poc.database_stack import DatabaseStack
from web_app_poc.costly_resources_stack import CostlyResourcesStack
from web_app_poc.website_stack import WebsiteStack


app = cdk.App()


hosted_zone = route53.HostedZone.from_lookup(
    app,
    "HostedZone",
    domain_name="crawfordhost.com"
)

PlatformStack(app, "PlatformStack", hosted_zone=hosted_zone)
ImageBuilderStack(app, "ImageBuilderStack")
DatabaseStack(app, "DatabaseStack")
CostlyResourcesStack(app, "CostlyResourcesStack")
WebsiteStack(app, "WebsiteStack")

app.synth()
