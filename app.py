#!/usr/bin/env python3

import aws_cdk as cdk

from web_app_poc.platform_stack import PlatformStack
from web_app_poc.image_builder_stack import ImageBuilderStack
from web_app_poc.database_stack import DatabaseStack
from web_app_poc.costly_resources_stack import CostlyResourcesStack
from web_app_poc.website_stack import WebsiteStack

app = cdk.App()

env = cdk.Environment(account="501517501319", region="ap-southeast-2")

platform_stack = PlatformStack(app, "PlatformStack", env=env)
ImageBuilderStack(app, "ImageBuilderStack", platform_stack=platform_stack, env=env)
DatabaseStack(app, "DatabaseStack", platform_stack=platform_stack, env=env)
costly_resources_stack = CostlyResourcesStack(app, "CostlyResourcesStack", platform_stack=platform_stack, env=env)
WebsiteStack(app, "WebsiteStack", platform_stack=platform_stack, costly_resources_stack=costly_resources_stack, env=env)

app.synth()
