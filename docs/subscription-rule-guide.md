# 订阅规则编写说明

本文说明 UniSub 中“订阅规则”的写法。订阅规则是最终配置中策略组、规则提供器和分流规则的唯一来源。

运行时只读取数据库中当前输出订阅选择的规则；未选择时读取数据库系统默认规则。`backend/app/seeds/default_rule.yaml` 只在系统初始化或显式补装时复制进数据库，不是运行时兜底。数据库规则缺失、禁用或校验失败时，本次生成直接失败。

## 1. 规则内容是什么

订阅规则使用一个 YAML 文档描述：

```yaml
proxy-groups:
  - name: 节点选择
    type: select
    proxies: [自动选择, DIRECT]
  - name: 自动选择
    type: url-test
    url: https://www.gstatic.com/generate_204
    interval: 300
    include-all-proxies: true
rule-providers:
  geoip-cn:
    sing-box:
      type: remote
      format: binary
      url: https://raw.githubusercontent.com/SagerNet/sing-geoip/rule-set/geoip-cn.srs
rules:
  - DOMAIN-SUFFIX,google.com,节点选择
  - GEOIP,CN,DIRECT
  - MATCH,节点选择
```

系统据此生成：

- `proxies`：由你选择的原始订阅节点生成。
- `proxy-groups`：只生成被 `rules` 引用的策略组及其依赖组。
- `rule-providers`：只生成 `RULE-SET`、`GEOIP` 或 `GEOSITE` 实际需要的提供器。
- `rules`：使用文档中的分流规则。

`include-all-proxies: true` 会在生成时展开为当前订阅的实际节点；可以配合 `filter`、`exclude-filter` 和 `exclude-type` 筛选。`dns`、`mixed-port` 等运行参数仍属于系统输出模板。

## 2. 最小可用示例

```yaml
proxy-groups:
  - name: 节点选择
    type: select
    include-all-proxies: true
rules:
  - MATCH,节点选择
```

含义：

- 其他所有流量走 `节点选择`。

`MATCH` 是兜底规则，必须存在，建议永远放在最后。

## 3. 推荐基础规则

下面各节为 `rules` 片段，使用时需与第 1 节的 `proxy-groups` 和所需 `rule-providers` 放在同一文档中。

```yaml
rules:
  - DOMAIN-SUFFIX,google.com,节点选择
  - DOMAIN-SUFFIX,youtube.com,节点选择
  - DOMAIN-SUFFIX,openai.com,节点选择
  - DOMAIN-SUFFIX,github.com,节点选择
  - DOMAIN-SUFFIX,telegram.org,节点选择
  - DOMAIN-SUFFIX,t.me,节点选择
  - GEOIP,CN,DIRECT
  - MATCH,节点选择
```

这份规则适合大多数“国内直连，常见境外服务走代理”的场景。

## 4. 可引用的策略组

规则最后一段是策略名，例如：

```yaml
- DOMAIN-SUFFIX,google.com,节点选择
```

这里的 `节点选择` 就是策略组名称。它必须在同一规则文档的 `proxy-groups` 中声明。系统默认规则提供下列常用定义，复制默认规则后可以自由增删：

| 策略组 | 用途 |
| --- | --- |
| `节点选择` | 主选择组，通常作为默认代理出口 |
| `自动选择` | 对全部节点做延迟测试并自动选择 |
| `故障转移` | 当前节点不可用时自动切换 |
| `香港节点` | 自动归类香港节点 |
| `日本节点` | 自动归类日本节点 |
| `美国节点` | 自动归类美国节点 |
| `新加坡节点` | 自动归类新加坡节点 |
| `台湾节点` | 自动归类台湾节点 |
| `DIRECT` | 直连 |
| `REJECT` | 拒绝连接 |

地区策略组通过 `include-all-proxies: true` 与 `filter` 动态归类。例如：

```yaml
proxy-groups:
  - name: 香港节点
    type: select
    include-all-proxies: true
    filter: '(?i)HK|Hong Kong|香港|港'
```

如果 `rules` 没有引用某个策略组，该组即使在规则文档中有定义，也不会进入最终配置。如果引用的筛选组没有任何可用节点，生成会失败，避免输出不可用的空策略组。

## 5. 常见规则类型

订阅规则沿用 Clash / Mihomo 的规则写法。常用类型如下：

```yaml
rules:
  # 域名后缀匹配
  - DOMAIN-SUFFIX,google.com,节点选择

  # 完整域名匹配
  - DOMAIN,www.google.com,节点选择

  # 域名关键词匹配
  - DOMAIN-KEYWORD,google,节点选择

  # IP CIDR 匹配
  - IP-CIDR,8.8.8.8/32,节点选择

  # 中国大陆 IP 直连
  - GEOIP,CN,DIRECT

  # 最终兜底
  - MATCH,节点选择
```

### 5.1 Sing-Box 输出兼容范围

生成 Sing-Box 配置时，UniSub 当前可以转换以下 Clash / Mihomo 规则类型：

- `DOMAIN`
- `DOMAIN-SUFFIX`
- `DOMAIN-KEYWORD`
- `IP-CIDR`
- `IP-CIDR6`
- `SRC-IP-CIDR`
- `PROCESS-NAME`
- `DST-PORT`
- `SRC-PORT`
- `NETWORK`
- `GEOIP`
- `GEOSITE`
- `RULE-SET`
- `MATCH`

`DST-PORT` 和 `SRC-PORT` 的匹配内容必须是整数。`GEOIP`、`GEOSITE` 和 `RULE-SET` 必须能在同一规则文档的 `rule-providers` 中解析到对应的 `sing-box` 定义。

如果规则包含当前无法转换的类型、端口值无效，或缺少 Sing-Box 规则提供器定义，Sing-Box 配置生成会直接失败。系统不会静默忽略该规则，也不会回退到硬编码或空规则配置。Clash / Clash Meta 输出仍按原始规则字符串生成，因此创建多平台输出订阅前，应按目标平台检查规则兼容性。

规则基本格式：

```yaml
- 规则类型,匹配内容,策略组
```

`MATCH` 规则没有匹配内容：

```yaml
- MATCH,节点选择
```

## 6. 写法原则

规则按从上到下的顺序匹配，命中第一条后停止继续匹配。推荐顺序：

1. 特定域名或服务规则。
2. 局域网、广告拦截、特殊直连或拒绝规则。
3. 地区/IP 规则，例如 `GEOIP,CN,DIRECT`。
4. 最后一条 `MATCH` 兜底规则。

示例：

```yaml
rules:
  - DOMAIN-SUFFIX,example-blocked.com,REJECT
  - DOMAIN-SUFFIX,company.example.com,DIRECT
  - DOMAIN-SUFFIX,github.com,节点选择
  - GEOIP,CN,DIRECT
  - MATCH,节点选择
```

## 7. 分流到指定地区节点

如果你希望某些服务固定走某个地区，可以直接引用地区策略组：

```yaml
rules:
  - DOMAIN-SUFFIX,netflix.com,美国节点
  - DOMAIN-SUFFIX,abema.tv,日本节点
  - DOMAIN-SUFFIX,viu.com,香港节点
  - GEOIP,CN,DIRECT
  - MATCH,节点选择
```

使用地区策略组前，请确认最终输出中对应地区组有节点。否则客户端可能因为引用空组或不存在的组而报错。

## 8. 拒绝广告或指定域名

可以使用 `REJECT` 拒绝某些域名：

```yaml
rules:
  - DOMAIN-SUFFIX,ads.example.com,REJECT
  - DOMAIN-KEYWORD,tracking,REJECT
  - GEOIP,CN,DIRECT
  - MATCH,节点选择
```

不建议写过于宽泛的关键词，例如 `ad`、`api`、`cdn`，这类关键词容易误伤正常网站。

## 9. 校验要求

后端保存规则前会做基础校验：

- 内容必须是合法 YAML。
- 顶层必须是对象，并包含 `rules`。
- `rules` 必须是非空数组。
- `rules` 中每一项都必须是字符串。
- 每条规则至少要包含规则类型和策略组。
- 自定义策略必须在 `proxy-groups` 中定义，组名不能重复。
- `RULE-SET` 必须引用同一文档中存在的 `rule-providers`。
- 策略组必须提供 `proxies`，或启用 `include-all-proxies`。
- 必须包含一条 `MATCH` 兜底规则。
- 策略组类型只能使用 `select`、`url-test`、`fallback` 或 `load-balance`。
- `filter`、`exclude-filter` 和 `exclude-type` 必须是有效的正则表达式。
- 生成 Sing-Box 时，规则类型、端口值和规则提供器还必须满足第 5.1 节的目标平台要求。

有效：

```yaml
proxy-groups:
  - name: 节点选择
    type: select
    include-all-proxies: true
rules:
  - DOMAIN-SUFFIX,github.com,节点选择
  - MATCH,节点选择
```

无效，因为缺少 `MATCH`：

```yaml
rules:
  - DOMAIN-SUFFIX,github.com,节点选择
```

无效，因为 `rules` 不是数组：

```yaml
rules:
  DOMAIN-SUFFIX,github.com,节点选择
```

无效，因为数组项不是字符串：

```yaml
rules:
  - type: DOMAIN-SUFFIX
    domain: github.com
    policy: 节点选择
  - MATCH,节点选择
```

## 10. 常见问题

### 为什么规则文档不包含端口和 DNS

UniSub 会从原始订阅中解析节点，再把规则文档中的 `proxy-groups`、`rule-providers` 和 `rules` 转换为目标平台配置。端口、DNS、日志等运行参数由系统输出模板提供。

系统输出模板同样只从数据库读取。规则或模板内容变化后，旧生成缓存立即失效；源站故障回退也只允许使用由相同规则和模板内容生成的上一次结果。

### `MATCH` 应该走 `DIRECT` 还是 `节点选择`

取决于你的使用习惯：

```yaml
- MATCH,节点选择
```

表示未命中的流量默认走代理，适合代理优先。

```yaml
- MATCH,DIRECT
```

表示未命中的流量默认直连，适合只代理指定网站。

### `GEOIP,CN,DIRECT` 要不要放在最后

不要放在 `MATCH` 后面。`MATCH` 会匹配所有剩余流量，放在它后面的规则不会生效。

推荐：

```yaml
rules:
  - DOMAIN-SUFFIX,google.com,节点选择
  - GEOIP,CN,DIRECT
  - MATCH,节点选择
```

### 可以引用自定义策略组吗

可以。把自定义策略组写入同一规则文档的 `proxy-groups` 即可。未定义的策略组会在保存校验时被拒绝。

## 11. 保存前检查清单

保存订阅规则前，建议检查：

- YAML 缩进正确，顶层按需包含 `proxy-groups`、`rule-providers` 和 `rules`。
- 每条规则都用字符串形式写在 `- ` 后面。
- 每个自定义策略组都有对应定义，名称没有写错。
- 每个 `RULE-SET` 都有对应规则提供器。
- `MATCH` 存在，并且放在最后。
- 地区策略组只有在对应地区节点存在时才引用。
- 使用页面里的“校验”和“预览”确认最终 YAML 可以生成。
