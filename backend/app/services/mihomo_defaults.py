"""Default Clash Meta / Mihomo template, policy groups, and routing rules."""

MIHOMO_HEALTH_CHECK_URL = "https://www.gstatic.com/generate_204"

# Every dynamic service group exposes the same ordered options: the three
# managed exits, every original node, and the two built-in policies. The
# preferred-policy metadata remains available for routing documentation, but
# must not change the displayed option order.
MIHOMO_SERVICE_GROUP_DEFAULTS = [
    ("🏢 全球办公", "🚀 自选节点"),
    ("💬 社交媒体", "🚀 自选节点"),
    ("🤖 人工智能", "🚀 自选节点"),
    ("🧑‍💻 开发工具", "🚀 自选节点"),
    ("☁️ Cloudflare", "🚀 自选节点"),
    ("🎮 游戏平台", "⚡ 自动选择"),
    ("🕹️ 游戏联机", "⚡ 自动选择"),
    ("⬇️ 下载与更新", "DIRECT"),
    ("✈️ Telegram", "🚀 自选节点"),
    ("🎵 TikTok", "🚀 自选节点"),
    ("▶️ YouTube", "🚀 自选节点"),
    ("🎬 HBO", "🚀 自选节点"),
    ("🎞️ Netflix", "🚀 自选节点"),
    ("🏰 Disney+", "🚀 自选节点"),
    ("📦 Amazon Prime", "🚀 自选节点"),
    ("📺 国外流媒体", "🚀 自选节点"),
    ("Ⓜ️ 微软服务", "🚀 自选节点"),
    ("🍎 苹果服务", "🚀 自选节点"),
    ("🔍 谷歌服务", "🚀 自选节点"),
    ("🇨🇳 中国大陆网络", "DIRECT"),
    ("🏠 私有网络", "DIRECT"),
    ("🧲 BT/PT服务", "DIRECT"),
    ("🛑 广告服务", "REJECT"),
    ("🕵️ 跟踪统计", "REJECT"),
    ("🐟 漏网之鱼", "🚀 自选节点"),
]

DEFAULT_CLASH_META_TEMPLATE = """\
mixed-port: 7890
allow-lan: true
mode: rule
log-level: info
ipv6: false
unified-delay: true
tcp-concurrent: true
find-process-mode: strict
global-client-fingerprint: chrome
profile:
  store-selected: true
  store-fake-ip: true
dns:
  enable: true
  listen: 0.0.0.0:1053
  ipv6: false
  enhanced-mode: fake-ip
  fake-ip-range: 198.18.0.1/16
  fake-ip-filter:
    - '*.lan'
    - '*.local'
    - '*.home.arpa'
    - 'nutsim.com'
    - '+.nutsim.com'
    - 'nutsim.cn'
    - '+.nutsim.cn'
  use-hosts: true
  use-system-hosts: true
  default-nameserver:
    - 223.5.5.5
    - 119.29.29.29
  nameserver:
    - https://dns.alidns.com/dns-query
    - https://doh.pub/dns-query
  fallback:
    - tls://1.1.1.1
    - tls://8.8.8.8
  fallback-filter:
    geoip: true
    geoip-code: CN
    geosite:
      - gfw
  proxy-server-nameserver:
    - https://dns.alidns.com/dns-query
    - https://doh.pub/dns-query
  nameserver-policy:
    'nutsim.com':
      - 10.6.106.53
      - 180.184.1.1
    '+.nutsim.com':
      - 10.6.106.53
      - 180.184.1.1
    'nutsim.cn':
      - 10.6.106.53
      - 180.184.1.1
    '+.nutsim.cn':
      - 10.6.106.53
      - 180.184.1.1
    'geosite:cn':
      - https://dns.alidns.com/dns-query
      - https://doh.pub/dns-query
rule-providers:
  ads-domain:
    type: http
    behavior: domain
    format: mrs
    path: ./ruleset/ads-domain.mrs
    url: https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geosite/category-ads-all.mrs
    interval: 86400
  tracker-domain:
    type: http
    behavior: domain
    format: mrs
    path: ./ruleset/tracker-domain.mrs
    url: https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geosite/tracker.mrs
    interval: 86400
  cloudflare-ip:
    type: http
    behavior: ipcidr
    format: mrs
    path: ./ruleset/cloudflare-ip.mrs
    url: https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geoip/cloudflare.mrs
    interval: 86400
  telegram-ip:
    type: http
    behavior: ipcidr
    format: mrs
    path: ./ruleset/telegram-ip.mrs
    url: https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geoip/telegram.mrs
    interval: 86400
"""

DEFAULT_SYSTEM_RULE_CONTENT = """\
rules:
  # 私有网络必须优先于公网服务，nutsim 流量与 DNS 策略相互独立。
  - DOMAIN-SUFFIX,nutsim.com,🏠 私有网络
  - DOMAIN-SUFFIX,nutsim.cn,🏠 私有网络
  - DOMAIN-SUFFIX,lan,🏠 私有网络
  - DOMAIN-SUFFIX,local,🏠 私有网络
  - DOMAIN-SUFFIX,home.arpa,🏠 私有网络
  - DOMAIN,router.local,🏠 私有网络
  - DOMAIN,router.lan,🏠 私有网络
  - DOMAIN-SUFFIX,miwifi.com,🏠 私有网络
  - DOMAIN-SUFFIX,tplogin.cn,🏠 私有网络
  - DOMAIN-SUFFIX,tendawifi.com,🏠 私有网络
  - DOMAIN,nas.local,🏠 私有网络
  - DOMAIN,nas.lan,🏠 私有网络
  - DOMAIN,synology.local,🏠 私有网络
  - IP-CIDR,0.0.0.0/8,🏠 私有网络,no-resolve
  - IP-CIDR,10.0.0.0/8,🏠 私有网络,no-resolve
  - IP-CIDR,100.64.0.0/10,🏠 私有网络,no-resolve
  - IP-CIDR,127.0.0.0/8,🏠 私有网络,no-resolve
  - IP-CIDR,169.254.0.0/16,🏠 私有网络,no-resolve
  - IP-CIDR,172.16.0.0/12,🏠 私有网络,no-resolve
  - IP-CIDR,192.168.0.0/16,🏠 私有网络,no-resolve
  - IP-CIDR,224.0.0.0/4,🏠 私有网络,no-resolve
  - IP-CIDR,240.0.0.0/4,🏠 私有网络,no-resolve

  # 广告和跟踪默认拦截；Cloudflare Insights 必须先于 Cloudflare 命中。
  - DOMAIN-SUFFIX,cloudflareinsights.com,🕵️ 跟踪统计
  - RULE-SET,ads-domain,🛑 广告服务
  - RULE-SET,tracker-domain,🕵️ 跟踪统计

  # 下载与更新先于 Apple、Microsoft 和游戏平台。
  - DOMAIN-SUFFIX,steamcontent.com,⬇️ 下载与更新
  - DOMAIN-SUFFIX,aaplimg.com,⬇️ 下载与更新
  - DOMAIN-SUFFIX,apple-cloudkit.com,⬇️ 下载与更新
  - DOMAIN,swcdn.apple.com,⬇️ 下载与更新
  - DOMAIN,swdist.apple.com,⬇️ 下载与更新
  - DOMAIN,swscan.apple.com,⬇️ 下载与更新
  - DOMAIN,updates.cdn-apple.com,⬇️ 下载与更新
  - DOMAIN-SUFFIX,windowsupdate.com,⬇️ 下载与更新
  - DOMAIN,update.microsoft.com,⬇️ 下载与更新
  - DOMAIN,delivery.mp.microsoft.com,⬇️ 下载与更新
  - DOMAIN,officecdn.microsoft.com,⬇️ 下载与更新
  - DOMAIN,download.visualstudio.microsoft.com,⬇️ 下载与更新
  - DOMAIN,vscode.download.prss.microsoft.com,⬇️ 下载与更新

  # 全球办公
  - DOMAIN-SUFFIX,larksuite.com,🏢 全球办公
  - DOMAIN-SUFFIX,larkoffice.com,🏢 全球办公
  - DOMAIN-SUFFIX,zoom.us,🏢 全球办公
  - DOMAIN-SUFFIX,zoom.com,🏢 全球办公
  - DOMAIN-SUFFIX,zoomgov.com,🏢 全球办公
  - DOMAIN-SUFFIX,slack.com,🏢 全球办公
  - DOMAIN-SUFFIX,slack-edge.com,🏢 全球办公
  - DOMAIN-SUFFIX,notion.so,🏢 全球办公
  - DOMAIN-SUFFIX,atlassian.com,🏢 全球办公
  - DOMAIN-SUFFIX,atlassian.net,🏢 全球办公
  - DOMAIN-SUFFIX,dropbox.com,🏢 全球办公

  # 社交媒体
  - DOMAIN-SUFFIX,x.com,💬 社交媒体
  - DOMAIN-SUFFIX,twitter.com,💬 社交媒体
  - DOMAIN-SUFFIX,t.co,💬 社交媒体
  - DOMAIN-SUFFIX,twimg.com,💬 社交媒体
  - DOMAIN-SUFFIX,facebook.com,💬 社交媒体
  - DOMAIN-SUFFIX,fb.com,💬 社交媒体
  - DOMAIN-SUFFIX,fbcdn.net,💬 社交媒体
  - DOMAIN-SUFFIX,instagram.com,💬 社交媒体
  - DOMAIN-SUFFIX,cdninstagram.com,💬 社交媒体
  - DOMAIN-SUFFIX,threads.net,💬 社交媒体
  - DOMAIN-SUFFIX,whatsapp.com,💬 社交媒体
  - DOMAIN-SUFFIX,whatsapp.net,💬 社交媒体
  - DOMAIN-SUFFIX,reddit.com,💬 社交媒体
  - DOMAIN-SUFFIX,redd.it,💬 社交媒体
  - DOMAIN-SUFFIX,redditmedia.com,💬 社交媒体
  - DOMAIN-SUFFIX,redditstatic.com,💬 社交媒体
  - DOMAIN-SUFFIX,discord.com,💬 社交媒体
  - DOMAIN-SUFFIX,discord.gg,💬 社交媒体
  - DOMAIN-SUFFIX,discordapp.com,💬 社交媒体
  - DOMAIN-SUFFIX,discordapp.net,💬 社交媒体
  - DOMAIN-SUFFIX,fansone.co,💬 社交媒体

  # 人工智能（必须先于 Google 通配规则）。
  - DOMAIN-SUFFIX,openai.com,🤖 人工智能
  - DOMAIN-SUFFIX,chatgpt.com,🤖 人工智能
  - DOMAIN-SUFFIX,oaistatic.com,🤖 人工智能
  - DOMAIN-SUFFIX,oaiusercontent.com,🤖 人工智能
  - DOMAIN-SUFFIX,anthropic.com,🤖 人工智能
  - DOMAIN-SUFFIX,claude.ai,🤖 人工智能
  - DOMAIN-SUFFIX,x.ai,🤖 人工智能
  - DOMAIN-SUFFIX,grok.com,🤖 人工智能
  - DOMAIN,gemini.google.com,🤖 人工智能
  - DOMAIN-SUFFIX,perplexity.ai,🤖 人工智能
  - DOMAIN-SUFFIX,poe.com,🤖 人工智能
  - DOMAIN-SUFFIX,huggingface.co,🤖 人工智能

  # 开发工具
  - DOMAIN-SUFFIX,github.com,🧑‍💻 开发工具
  - DOMAIN-SUFFIX,githubusercontent.com,🧑‍💻 开发工具
  - DOMAIN-SUFFIX,githubassets.com,🧑‍💻 开发工具
  - DOMAIN-SUFFIX,github.io,🧑‍💻 开发工具
  - DOMAIN-SUFFIX,gitlab.com,🧑‍💻 开发工具
  - DOMAIN-SUFFIX,gitlab-static.net,🧑‍💻 开发工具
  - DOMAIN-SUFFIX,npmjs.com,🧑‍💻 开发工具
  - DOMAIN-SUFFIX,npmjs.org,🧑‍💻 开发工具
  - DOMAIN-SUFFIX,pypi.org,🧑‍💻 开发工具
  - DOMAIN-SUFFIX,pythonhosted.org,🧑‍💻 开发工具
  - DOMAIN-SUFFIX,docker.com,🧑‍💻 开发工具
  - DOMAIN-SUFFIX,docker.io,🧑‍💻 开发工具
  - DOMAIN-SUFFIX,brew.sh,🧑‍💻 开发工具
  - DOMAIN-SUFFIX,jetbrains.com,🧑‍💻 开发工具
  - DOMAIN,marketplace.visualstudio.com,🧑‍💻 开发工具
  - DOMAIN-SUFFIX,rubygems.org,🧑‍💻 开发工具
  - DOMAIN-SUFFIX,maven.org,🧑‍💻 开发工具
  - DOMAIN,maven.apache.org,🧑‍💻 开发工具
  - DOMAIN-SUFFIX,gradle.org,🧑‍💻 开发工具
  - DOMAIN-SUFFIX,golang.org,🧑‍💻 开发工具
  - DOMAIN-SUFFIX,crates.io,🧑‍💻 开发工具

  # Cloudflare；公共 DNS 不进入 Cloudflare 出口组。
  - DOMAIN-SUFFIX,cloudflare-dns.com,DIRECT
  - DOMAIN-SUFFIX,one.one.one.one,DIRECT
  - IP-CIDR,1.1.1.1/32,DIRECT,no-resolve
  - IP-CIDR,1.0.0.1/32,DIRECT,no-resolve
  - DOMAIN-SUFFIX,cloudflare.com,☁️ Cloudflare
  - DOMAIN-SUFFIX,workers.dev,☁️ Cloudflare
  - DOMAIN-SUFFIX,pages.dev,☁️ Cloudflare
  - DOMAIN-SUFFIX,cloudflarestorage.com,☁️ Cloudflare
  - DOMAIN-SUFFIX,cloudflarestream.com,☁️ Cloudflare
  - RULE-SET,cloudflare-ip,☁️ Cloudflare,no-resolve

  # 游戏平台与联机
  - DOMAIN-SUFFIX,steampowered.com,🎮 游戏平台
  - DOMAIN-SUFFIX,steamcommunity.com,🎮 游戏平台
  - DOMAIN-SUFFIX,steamstatic.com,🎮 游戏平台
  - DOMAIN-SUFFIX,epicgames.com,🎮 游戏平台
  - DOMAIN-SUFFIX,unrealengine.com,🎮 游戏平台
  - DOMAIN-SUFFIX,battle.net,🎮 游戏平台
  - DOMAIN-SUFFIX,blizzard.com,🎮 游戏平台
  - DOMAIN-SUFFIX,ubisoft.com,🎮 游戏平台
  - DOMAIN-SUFFIX,ubi.com,🎮 游戏平台
  - DOMAIN-SUFFIX,ea.com,🎮 游戏平台
  - DOMAIN-SUFFIX,origin.com,🎮 游戏平台
  - DOMAIN-SUFFIX,rockstargames.com,🎮 游戏平台
  - DOMAIN-SUFFIX,playstation.com,🎮 游戏平台
  - DOMAIN-SUFFIX,playstation.net,🎮 游戏平台
  - DOMAIN-SUFFIX,xbox.com,🎮 游戏平台
  - DOMAIN-SUFFIX,xboxlive.com,🎮 游戏平台
  - DOMAIN-SUFFIX,nintendo.com,🎮 游戏平台
  - DOMAIN-SUFFIX,nintendo.net,🎮 游戏平台
  - DOMAIN-SUFFIX,steamserver.net,🕹️ 游戏联机
  - DOMAIN-SUFFIX,epicgames.dev,🕹️ 游戏联机
  - DOMAIN-SUFFIX,discord.media,🕹️ 游戏联机

  # Telegram
  - DOMAIN-SUFFIX,telegram.org,✈️ Telegram
  - DOMAIN-SUFFIX,t.me,✈️ Telegram
  - DOMAIN-SUFFIX,cdn-telegram.org,✈️ Telegram
  - DOMAIN-SUFFIX,tdesktop.com,✈️ Telegram
  - RULE-SET,telegram-ip,✈️ Telegram,no-resolve

  # TikTok
  - DOMAIN-SUFFIX,tiktok.com,🎵 TikTok
  - DOMAIN-SUFFIX,tiktokv.com,🎵 TikTok
  - DOMAIN-SUFFIX,tiktokcdn.com,🎵 TikTok
  - DOMAIN-SUFFIX,tiktokcdn-us.com,🎵 TikTok
  - DOMAIN-SUFFIX,tiktokstatic.com,🎵 TikTok
  - DOMAIN-SUFFIX,byteoversea.com,🎵 TikTok

  # YouTube（必须先于 Google 通配规则）。
  - DOMAIN-SUFFIX,youtube.com,▶️ YouTube
  - DOMAIN-SUFFIX,youtu.be,▶️ YouTube
  - DOMAIN-SUFFIX,googlevideo.com,▶️ YouTube
  - DOMAIN-SUFFIX,ytimg.com,▶️ YouTube
  - DOMAIN,youtube.googleapis.com,▶️ YouTube

  # 独立流媒体
  - DOMAIN-SUFFIX,hbo.com,🎬 HBO
  - DOMAIN-SUFFIX,hbomax.com,🎬 HBO
  - DOMAIN-SUFFIX,max.com,🎬 HBO
  - DOMAIN-SUFFIX,hbonow.com,🎬 HBO
  - DOMAIN-SUFFIX,hboasia.com,🎬 HBO
  - DOMAIN-SUFFIX,netflix.com,🎞️ Netflix
  - DOMAIN-SUFFIX,nflxvideo.net,🎞️ Netflix
  - DOMAIN-SUFFIX,nflximg.net,🎞️ Netflix
  - DOMAIN-SUFFIX,nflxext.com,🎞️ Netflix
  - DOMAIN-SUFFIX,nflxso.net,🎞️ Netflix
  - DOMAIN-SUFFIX,disneyplus.com,🏰 Disney+
  - DOMAIN-SUFFIX,dssott.com,🏰 Disney+
  - DOMAIN-SUFFIX,disney.com,🏰 Disney+
  - DOMAIN-SUFFIX,disneypluscdn.com,🏰 Disney+
  - DOMAIN-SUFFIX,primevideo.com,📦 Amazon Prime
  - DOMAIN-SUFFIX,amazonvideo.com,📦 Amazon Prime
  - DOMAIN-SUFFIX,media-amazon.com,📦 Amazon Prime

  # 其他国外流媒体
  - DOMAIN-SUFFIX,hulu.com,📺 国外流媒体
  - DOMAIN-SUFFIX,huluim.com,📺 国外流媒体
  - DOMAIN-SUFFIX,peacocktv.com,📺 国外流媒体
  - DOMAIN-SUFFIX,paramountplus.com,📺 国外流媒体
  - DOMAIN-SUFFIX,spotify.com,📺 国外流媒体
  - DOMAIN-SUFFIX,scdn.co,📺 国外流媒体
  - DOMAIN-SUFFIX,twitch.tv,📺 国外流媒体
  - DOMAIN-SUFFIX,ttvnw.net,📺 国外流媒体
  - DOMAIN-SUFFIX,jtvnw.net,📺 国外流媒体
  - DOMAIN-SUFFIX,dazn.com,📺 国外流媒体
  - DOMAIN-SUFFIX,bbc.co.uk,📺 国外流媒体
  - DOMAIN-SUFFIX,bbci.co.uk,📺 国外流媒体

  # Microsoft
  - DOMAIN,login.live.com,Ⓜ️ 微软服务
  - DOMAIN,account.microsoft.com,Ⓜ️ 微软服务
  - DOMAIN,login.microsoftonline.com,Ⓜ️ 微软服务
  - DOMAIN-SUFFIX,office.com,Ⓜ️ 微软服务
  - DOMAIN-SUFFIX,office365.com,Ⓜ️ 微软服务
  - DOMAIN-SUFFIX,microsoft365.com,Ⓜ️ 微软服务
  - DOMAIN,onedrive.live.com,Ⓜ️ 微软服务
  - DOMAIN-SUFFIX,1drv.ms,Ⓜ️ 微软服务
  - DOMAIN,teams.microsoft.com,Ⓜ️ 微软服务
  - DOMAIN-SUFFIX,bing.com,Ⓜ️ 微软服务
  - DOMAIN-SUFFIX,azure.com,Ⓜ️ 微软服务

  # Apple
  - DOMAIN-SUFFIX,icloud.com,🍎 苹果服务
  - DOMAIN-SUFFIX,icloud-content.com,🍎 苹果服务
  - DOMAIN,apps.apple.com,🍎 苹果服务
  - DOMAIN,itunes.apple.com,🍎 苹果服务
  - DOMAIN,appleid.apple.com,🍎 苹果服务
  - DOMAIN,music.apple.com,🍎 苹果服务
  - DOMAIN,tv.apple.com,🍎 苹果服务

  # Google
  - DOMAIN-SUFFIX,google.com,🔍 谷歌服务
  - DOMAIN-SUFFIX,gmail.com,🔍 谷歌服务
  - DOMAIN-SUFFIX,gvt1.com,🔍 谷歌服务
  - DOMAIN-SUFFIX,googleapis.com,🔍 谷歌服务
  - DOMAIN-SUFFIX,gstatic.com,🔍 谷歌服务

  # BT/PT 进程规则；该组默认直连，用户可切换为 REJECT。
  - PROCESS-NAME,qbittorrent,🧲 BT/PT服务
  - PROCESS-NAME,qbittorrent.exe,🧲 BT/PT服务
  - PROCESS-NAME,transmission-daemon,🧲 BT/PT服务
  - PROCESS-NAME,transmission-gtk,🧲 BT/PT服务
  - PROCESS-NAME,BitComet.exe,🧲 BT/PT服务
  - PROCESS-NAME,uTorrent.exe,🧲 BT/PT服务

  # 中国大陆补充域名、GEOSITE 与 GEOIP。
  - DOMAIN-SUFFIX,qq.com,🇨🇳 中国大陆网络
  - DOMAIN,weixin.qq.com,🇨🇳 中国大陆网络
  - DOMAIN-SUFFIX,weibo.com,🇨🇳 中国大陆网络
  - DOMAIN-SUFFIX,bilibili.com,🇨🇳 中国大陆网络
  - DOMAIN-SUFFIX,zhihu.com,🇨🇳 中国大陆网络
  - DOMAIN-SUFFIX,baidu.com,🇨🇳 中国大陆网络
  - DOMAIN-SUFFIX,alipay.com,🇨🇳 中国大陆网络
  - DOMAIN-SUFFIX,taobao.com,🇨🇳 中国大陆网络
  - DOMAIN-SUFFIX,tmall.com,🇨🇳 中国大陆网络
  - DOMAIN-SUFFIX,jd.com,🇨🇳 中国大陆网络
  - DOMAIN-SUFFIX,douyin.com,🇨🇳 中国大陆网络
  - DOMAIN-SUFFIX,byteimg.com,🇨🇳 中国大陆网络
  - DOMAIN-SUFFIX,aliyun.com,🇨🇳 中国大陆网络
  - DOMAIN-SUFFIX,tencentcloud.com,🇨🇳 中国大陆网络
  - DOMAIN-SUFFIX,huaweicloud.com,🇨🇳 中国大陆网络
  - DOMAIN-SUFFIX,volcengine.com,🇨🇳 中国大陆网络
  - DOMAIN-SUFFIX,ucloud.cn,🇨🇳 中国大陆网络
  - DOMAIN-SUFFIX,qiniu.com,🇨🇳 中国大陆网络
  - GEOSITE,CN,🇨🇳 中国大陆网络
  - GEOIP,CN,🇨🇳 中国大陆网络,no-resolve

  # 所有规则之后的唯一兜底。
  - MATCH,🐟 漏网之鱼
"""
