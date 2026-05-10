#!/usr/bin/env python3

import aws_cdk as cdk

from web_app_poc.website_stack import WebsiteStack


app = cdk.App()


PlatformStack(app, "PlatformStack")
ImageBuilderStack(app, "ImageBuilderStack")
DatabaseStack(app, "DatabaseStack")
CostlyResourcesStack(app, "CostlyResourcesStack")
WebsiteStack(app, "WebsiteStack")

app.synth()
