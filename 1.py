from openai import OpenAI

# 1. 初始化客户端，替换为 Jeniya 的专属接口和你的 Key
client = OpenAI(
    api_key="sk-2OqL5tTfTHXnkr63hGfgHxxeyspDCMlUzSNb3r0Vxfy8D0QZ", 
    base_url="https://api-cf.b886.top/v1"
)

# 2. 发起请求调用 gpt5.4 api
resp = client.chat.completions.create(
    model="gpt-5.4-mini",
    messages=[
        {"role": "system", "content": "你是一个资深的Python架构师。"},
        {"role": "user", "content": "请简述一下在微服务架构中，如何保证数据的一致性？"}
    ],
    stream=True
)

print("正在生成内容：")
for chunk in resp:
    if chunk.choices[0].delta.content:
        # 实时打印每个 token
        print(chunk.choices[0].delta.content, end="", flush=True)

# import requests

# url = "https://docs.newapi.pro/v1/models"

# response = requests.request("GET", url, headers = {
#   "Authorization": "Bearer "
# })

# print(response.text)