from constructs import Construct
import aws_cdk as cdk
from aws_cdk import (
    Duration,
    Stack,
    Tags as tags
)


class WebsiteStack(Stack):

    def __init__(self, scope: Construct, construct_id: str, platform_stack, env, **kwargs) -> None:
        super().__init__(scope, construct_id, env=env, **kwargs)




        


