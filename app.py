#!/usr/bin/env python3

import aws_cdk as cdk
from web_app_poc.platform_stack import PlatformStack
from web_app_poc.image_builder_stack import ImageBuilderStack
from web_app_poc.database_stack import DatabaseStack
from web_app_poc.costly_resources_stack import CostlyResourcesStack
from web_app_poc.website_stack import WebsiteStack


app = cdk.App()


PlatformStack(app, "PlatformStack")
ImageBuilderStack(app, "ImageBuilderStack")
DatabaseStack(app, "DatabaseStack")
CostlyResourcesStack(app, "CostlyResourcesStack")
WebsiteStack(app, "WebsiteStack")

app.synth()
