"""
title: Bing Search with Content
author: assistant
version: 3.0
"""

import requests
from bs4 import BeautifulSoup
import re


class Tools:
    def search_and_read(self, query: str, num_fetch: int = 3) -> str:
        """
        搜索新闻并自动读取完整内容。
        
        重要提示：
        - 搜索中文内容时请使用中文关键词
        - 搜索最新新闻时请在关键词中加入"最新"、"今天"、"2026"等时间限定词
        - 例如：search_and_read("2026世界杯最新新闻")
        
        Args:
            query: 搜索关键词（建议用中文+时间限定词）
            num_fetch: 自动读取多少条结果的正文（默认3条）
        
        Returns:
            搜索结果 + 自动抓取的完整新闻内容
        """
        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Accept": "text/html,application/xhtml+xml",
                "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            }

            # 搜索
            url = f"https://cn.bing.com/search?q={requests.utils.quote(query)}"
            response = requests.get(url, headers=headers, timeout=20)

            if response.status_code != 200:
                return f"搜索失败: HTTP {response.status_code}"

            soup = BeautifulSoup(response.text, "lxml")
            
            # 收集搜索结果
            search_results = []
            links_to_fetch = []
            
            for item in soup.select("li.b_algo, .newsitem, li.b_ans")[:10]:
                title_elem = item.select_one("h2 a, a.title")
                if not title_elem:
                    continue

                title = title_elem.get_text(strip=True)
                link = title_elem.get("href", "")
                
                snippet_elem = item.select_one("p, .snpt, .b_caption p")
                snippet = snippet_elem.get_text(strip=True)[:200] if snippet_elem else ""
                
                # 提取日期
                date_match = re.search(r'(\d{4}年\d{1,2}月\d{1,2}日|\d+天前|\d+小时前|昨天|今天)', snippet)
                date_info = date_match.group(1) if date_match else ""

                search_results.append({
                    "title": title,
                    "link": link,
                    "snippet": snippet,
                    "date": date_info
                })
                links_to_fetch.append(link)

            if not search_results:
                return "未找到相关结果"

            # 构建输出
            output = f"=== 搜索结果摘要 ===\n"
            for i, r in enumerate(search_results[:5]):
                output += f"\n{i+1}. 【{r['title']}】\n"
                output += f"   时间: {r['date']}\n"
                output += f"   简介: {r['snippet'][:100]}\n"
                output += f"   链接: {r['link']}\n"

            # 自动抓取前3条的完整内容
            output += f"\n\n=== 详细新闻内容（自动抓取前{num_fetch}条）===\n"
            
            for i, link in enumerate(links_to_fetch[:num_fetch]):
                if not link.startswith("http"):
                    continue
                    
                try:
                    output += f"\n--- 新闻 {i+1} ---\n"
                    resp = requests.get(link, headers=headers, timeout=20)
                    
                    if resp.status_code == 200:
                        article_soup = BeautifulSoup(resp.text, "lxml")
                        
                        # 移除干扰元素
                        for tag in article_soup.select("script, style, nav, header, footer, .ad, .comment, .sidebar"):
                            tag.decompose()
                        
                        # 获取正文
                        article = article_soup.select_one("article, .article-content, .content, .news-content, #article, .main-content, body")
                        if article:
                            text = article.get_text(strip=True, separator="\n")
                            # 清理并截取
                            lines = [l.strip() for l in text.split("\n") if l.strip() and len(l.strip()) > 10]
                            content = "\n".join(lines[:30])
                            output += content[:2500] + "\n"
                        else:
                            output += "无法提取正文内容\n"
                    else:
                        output += f"获取失败: HTTP {resp.status_code}\n"
                        
                except Exception as e:
                    output += f"获取出错: {str(e)}\n"

            return output

        except requests.exceptions.Timeout:
            return "搜索超时，请稍后重试"
        except Exception as e:
            return f"搜索出错: {str(e)}"