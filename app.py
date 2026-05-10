#!/usr/bin/env python3

import aws_cdk as cdk

from web_app_poc.web_app_poc_stack import WebAppPocStack


app = cdk.App()
WebAppPocStack(app, "WebAppPocStack")

app.synth()
