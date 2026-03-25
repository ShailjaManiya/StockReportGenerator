import asyncio

async def background_task():
    """
    Background task
    """
    def wrapper(func , args , kwargs):
        """
        Wrapper to run the function in the background
        """
        asyncio.create_task(func(*args , **kwargs))
        return wrapper
    return wrapper
