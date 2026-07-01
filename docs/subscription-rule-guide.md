# 订阅规则编写说明

本文说明 UniSub 中“订阅规则”的写法。订阅规则用于决定最终 Clash / Mihomo 配置里的 `rules` 分流规则。

## 1. 规则内容是什么

在 UniSub 里，订阅规则不是完整的 Clash 配置文件，只需要填写一个包含 `rules` 的 YAML 片段：

```yaml
rules:
  - DOMAIN-SUFFIX,google.com,节点选择
  - GEOIP,CN,DIRECT
  - MATCH,节点选择
```

系统会自动生成以下内容：

- `proxies`：由你选择的原始订阅节点生成。
- `proxy-groups`：由系统内置策略组生成，并自动填充节点。
- `rules`：使用当前选择的订阅规则。

因此，规则文件里通常不要再写 `proxies`、`proxy-groups`、`dns`、`mixed-port` 等完整配置项。这些属于系统输出模板或自动生成内容。

## 2. 最小可用示例

```yaml
rules:
  - GEOIP,CN,DIRECT
  - MATCH,节点选择
```

含义：

- 中国大陆 IP 直连。
- 其他所有流量走 `节点选择`。

`MATCH` 是兜底规则，必须存在，建议永远放在最后。

## 3. 推荐基础规则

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

这里的 `节点选择` 就是策略组名称。当前系统默认生成并支持引用这些策略组：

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

地区策略组会根据节点名自动归类。例如节点名包含 `HK`、`香港`、`港` 会进入 `香港节点`；包含 `JP`、`Tokyo`、`日本` 会进入 `日本节点`。

注意：如果某个地区没有匹配到任何节点，该地区策略组可能不会出现在最终输出里。规则中引用地区组时，最好确保你的节点名称能被正确识别。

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
- 必须包含一条 `MATCH` 兜底规则。

有效：

```yaml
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

### 为什么只写 `rules`，不写完整配置

UniSub 会从原始订阅中解析节点，再统一生成完整 Clash / Mihomo YAML。规则只负责分流逻辑，完整配置由系统输出模板和生成器合成。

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

当前生成器默认只生成系统内置策略组。除非后续系统模板和生成器明确支持自定义策略组，否则规则里应优先引用本文列出的策略组，避免客户端加载失败。

## 11. 保存前检查清单

保存订阅规则前，建议检查：

- YAML 缩进正确，顶层只有 `rules:`。
- 每条规则都用字符串形式写在 `- ` 后面。
- 策略组名称没有写错，例如 `节点选择`、`DIRECT`、`REJECT`。
- `MATCH` 存在，并且放在最后。
- 地区策略组只有在对应地区节点存在时才引用。
- 使用页面里的“校验”和“预览”确认最终 YAML 可以生成。
