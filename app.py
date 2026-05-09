#!/usr/bin/env python3

import aws_cdk as cdk

from cdk_web_app_stack.cdk_web_app_stack_stack import CdkWebAppStackStack


app = cdk.App()
CdkWebAppStackStack(app, "CdkWebAppStackStack")

app.synth()
