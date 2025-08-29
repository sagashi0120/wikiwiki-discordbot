import discord
import asyncio
import requests
import re
import random
from urllib.parse import quote
from bs4 import BeautifulSoup
from datetime import datetime,timezone,timedelta
import config

print("WIKIWIKI Discord BOT\nバージョン 0.6.0 BETA")

pagetime = {}
pagediff = {}

class MessageButtonView(discord.ui.View):
	def __init__(self,client_instance,page_title: str,send_type: str,timeout = None):
		super().__init__(timeout = timeout)
		self.client_instance = client_instance

		if send_type == "comment":
			button_custom_id = f"view_comment_{page_title}"

			view_comment_button = discord.ui.Button(label = "コメント全体を表示",style = discord.ButtonStyle.success,custom_id = button_custom_id)
			view_comment_button.callback = self.view_comment_callback
			self.add_item(view_comment_button)

	async def view_comment_callback(self,interaction: discord.Interaction):
		try:
			actual_page_title = interaction.data["custom_id"].replace("view_comment_","")
		except Exception as e:
			print(f"❌ custom_idからのタイトル抽出失敗: {e}")
			await interaction.response.send_message("エラーが発生しました。もう一度お試しください。",ephemeral = True)
			return
		
		try:
			await interaction.response.defer(ephemeral = True)
			latest_comment = await self.client_instance.wikiwiki_page(actual_page_title)
			if latest_comment is False:
				await interaction.followup.send(f"## コメント表示 ##\nコメントの取得に失敗しました。ページが存在しないか、WikiWikiへのアクセスに問題がある可能性があります。",ephemeral = True)
			else:
				full_message = f"## コメント表示 ##\n※ この機能は開発・試験運用中です。問題がある可能性があります。\nコメント全体を表示します。\n```\n{latest_comment}\n```"
				if len(full_message) > 3850:
					await interaction.followup.send(f"## コメント表示 ##\n表示するコメントが長すぎます（Discordの制限を超えています）。\nWikiページで直接ご確認ください。",ephemeral = True)
				else:
					await interaction.followup.send(full_message,ephemeral = True)
		except Exception as e:
			print(f"❌ コメント表示ボタン処理失敗: {e}")
			if not interaction.response.is_done():
				await interaction.followup.send("コメントの表示中に予期せぬエラーが発生しました。",ephemeral = True)

class MyClient(discord.Client):
	async def setup_hook(self):
		self.add_view(MessageButtonView(self,"","comment"))
		print("永続的なViewを登録しました。")
	async def on_ready(self):
		print(f"ログインしました：{self.user}")
		await self.wikiwiki_list()
		await self.fetch_all_pages()
		self.bg_task = self.loop.create_task(self.run_periodically())
	async def on_message(self,message):
		global CHANNEL_ID
	async def discord_send(self,message,title,send_type):
		global CHANNEL_ID
		channel = client.get_channel(CHANNEL_ID)

		if not channel:
			print("❌ エラー: チャンネルが取得できません。")
			return
		
		view = MessageButtonView(self,title,send_type,timeout = None) 

		if message:
			try:
				await channel.send(message,view = view)
			except Exception as e:
				print(f"❌ メッセージ送信失敗: {e}")
				
	async def wikiwiki_page(self,title):
		global WIKI_NAME
		headers = {
			"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
			"Cache-Control": "no-store",
			"Pragma": "no-cache"
		}
		url = f"https://wikiwiki.jp/{WIKI_NAME}/::cmd/source?page={title}"
		response = requests.get(url,headers = headers)
		if response.status_code == 200:
			html_content = response.content

			soup = BeautifulSoup(html_content,"html.parser")
			elements = soup.select("code")
			for element in elements:
				text: str = element.text.strip()
				cmt_title = re.sub(r"コメント/","",title) 
				text = text.replace(f"[[{cmt_title}]]\n","")
			return text
		return False

	async def wikiwiki_list(self):
		global pagetime,pagediff,WIKI_NAME
		headers = {
			"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
			"Cache-Control": "no-store",
			"Pragma": "no-cache"
		}
		url = f"https://wikiwiki.jp/{WIKI_NAME}/::cmd/list"
		response = requests.get(url,headers = headers)
		if response.status_code == 200:
			html_content = response.content
			soup = BeautifulSoup(html_content,"html.parser")
			page_links = soup.select("a.rel-wiki-page")
			for link in page_links:
				title = link.get_text()
				pagetime[title] = ""
				pagediff[title] = ""
		else:
			print(f"❌ ページリストの取得に失敗しました。Status Code: {response.status_code}")

	async def fetch_all_pages(self):
		print("✅ 全ページの内容を取得しています...")
		for title in pagetime:
			content = await self.wikiwiki_page(title)
			if content:
				print(f"--- ページ: {title} ---")
				print(f"{content}\n")
			else:
				print(f"❌ ページ内容の取得に失敗しました: {title}")
		print("✅ 全ページの内容の取得が完了しました。")

	async def wikiwiki_diff(self,title):
		global WIKI_NAME
		headers = {
			"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
			"Cache-Control": "no-store",
			"Pragma": "no-cache"
		}
		url = f"https://wikiwiki.jp/{WIKI_NAME}/::cmd/diff?page={title}&r={random.randint(1,100000)}"
		response = requests.get(url,headers = headers)
		if response.status_code == 200:
			html_content = response.content.decode("utf-8")

			diff_text,diff_added,diff_removed = "",0,0
			content1,content2,content3 = "","",""
			contentLog,contentCheck = "",""

			lines = html_content.splitlines()
			for index,line in enumerate(lines):
				soup = BeautifulSoup(line,"html.parser")
				text = soup.get_text()
				if not text or text == " 追加された行はこの色です。" or text == " 削除された行はこの色です。":
					continue
				
				if '<span class="diff_removed">' in line:
					if content3:
						contentCheck = f"> {content3} [{content1} > {content2}]"
					elif content2:
						contentCheck = f"> {content2} [{content1}]"
					elif content1:
						contentCheck = f"> {content1}"

					if contentCheck != contentLog and contentCheck:
						contentLog = contentCheck
						diff_text += f"{contentCheck}\n"

					diff_text += f"- {text}\n"
					diff_removed += 1
				elif '<span class="diff_added">' in line:
					if content3:
						contentCheck = f"> {content3} [{content1} > {content2}]"
					elif content2:
						contentCheck = f"> {content2} [{content1}]"
					elif content1:
						contentCheck = f"> {content1}"

					if contentCheck != contentLog and contentCheck:
						contentLog = contentCheck
						diff_text += f"{contentCheck}\n"

					diff_text += f"+ {text}\n"
					diff_added += 1

				if text.startswith("***"):
					result = re.sub(r"\[\#[^\]]*\]","",text)
					result = result.replace("***","")
					result = result.lstrip(" 　")
					result = result.rstrip(" 　")

					content3 = f"{result}"
				elif text.startswith("**"):
					result = re.sub(r"\[\#[^\]]*\]","",text)
					result = result.replace("**","")
					result = result.lstrip(" 　")
					result = result.rstrip(" 　")

					content2 = f"{result}"
					content3 = ""
				elif text.startswith("*"):
					result = re.sub(r"\[\#[^\]]*\]","",text)
					result = result.replace("*","")
					result = result.lstrip(" 　")
					result = result.rstrip(" 　")

					content1 = f"{result}"
					content2,content3 = "",""

			if not diff_text.strip():
				diff_text = "[編集差分データがありません]"

			return [diff_text,diff_added,diff_removed]
		else:
			print(f"ページの取得に失敗しました。ステータスコード: {response.status_code}")
			return False

	async def wikiwiki_rss(self):
		global pagetime,pagediff,WIKI_NAME
		headers = {
			"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
			"Cache-Control": "no-store",
			"Pragma": "no-cache"
		}
		url = f"https://wikiwiki.jp/{WIKI_NAME}/::cmd/mixirss?r={random.randint(1,100000)}"
		response = requests.get(url,headers=headers)
		if response.status_code == 200:
			rdf_content = response.content
			soup = BeautifulSoup(rdf_content,"lxml-xml")

			for item in soup.find_all("item"):
				title = item.find("title").text if item.find("title") else "タイトルなし"
				date = item.find("dc:date").text if item.find("dc:date") else "日時なし"

				dt = datetime.fromisoformat(date)
				epoch = datetime(1970,1,1,tzinfo = timezone.utc)
				timestamp_ms = int((dt - epoch).total_seconds() * 1000)
				jst = timezone(timedelta(hours = 9))
				now = datetime.now(tz=timezone.utc).astimezone(jst)
				now_ms = int((now - epoch).total_seconds() * 1000)
				difference_ms = abs(now_ms - timestamp_ms)
				is_within_one_minute = difference_ms <= 119 * 1000

				print(f"{title},{date}")

				if not title in pagetime:
					pagetime[title] = "Created"
				
				if is_within_one_minute and title != "RecentCreated" and title != "RecentDeleted" and pagetime[title] != date:
					pagetime[title] = date
					diff = await self.wikiwiki_diff(title)
					
					if diff is not False and pagetime[title] != pagediff.get(title):
						pagediff[title] = diff
						send_message = None 

						if "コメント/" in title:
							comment_title = title.replace("コメント/","")
							type = "comment"
							if not diff[2]:
								send_message = f"## 新着コメント ##\n[{comment_title}](https://wikiwiki.jp/{WIKI_NAME}/{quote(comment_title,safe='')}) のコメントが更新されました！\n内容のご確認をしてください。\n操作▶[差分](https://wikiwiki.jp/{WIKI_NAME}/::cmd/diff?page={quote(title,safe='')})\n```diff\n{diff[0]}\n```"
							else:
								send_message = f"## コメント削除 ##\n[{comment_title}](https://wikiwiki.jp/{WIKI_NAME}/{quote(comment_title,safe='')}) のコメントが削除されました！\n内容のご確認をしてください。\n操作▶[差分](https://wikiwiki.jp/{WIKI_NAME}/::cmd/diff?page={quote(title,safe='')})\n```diff\n{diff[0]}\n```"
						else:
							type = "page"
							if not diff[2]:
								send_message = f"## 新規編集 ##\n[{title}](https://wikiwiki.jp/{WIKI_NAME}/{quote(title,safe='')}) に追加された文章があります。\n内容のご確認をしてください。\n操作▶[編集](https://wikiwiki.jp/{WIKI_NAME}/::cmd/edit?page={quote(title,safe='')})　[添付](https://wikiwiki.jp/{WIKI_NAME}/::cmd/attach?page={quote(title,safe='')})　[差分](https://wikiwiki.jp/{WIKI_NAME}/::cmd/diff?page={quote(title,safe='')})\n```diff\n{diff[0]}\n```"
							elif not diff[1]:
								send_message = f"## 新規編集 ##\n[{title}](https://wikiwiki.jp/{WIKI_NAME}/{quote(title,safe='')}) に削除された文章があります。\n内容のご確認をしてください。\n操作▶[編集](https://wikiwiki.jp/{WIKI_NAME}/::cmd/edit?page={quote(title,safe='')})　[添付](https://wikiwiki.jp/{WIKI_NAME}/::cmd/attach?page={quote(title,safe='')})　[差分](https://wikiwiki.jp/{WIKI_NAME}/::cmd/diff?page={quote(title,safe='')})\n```diff\n{diff[0]}\n```"
							else:
								send_message = f"## 新規編集 ##\n[{title}](https://wikiwiki.jp/{WIKI_NAME}/{quote(title,safe='')}) に編集された文章があります。\n内容のご確認をしてください。\n操作▶[編集](https://wikiwiki.jp/{WIKI_NAME}/::cmd/edit?page={quote(title,safe='')})　[添付](https://wikiwiki.jp/{WIKI_NAME}/::cmd/attach?page={quote(title,safe='')})　[差分](https://wikiwiki.jp/{WIKI_NAME}/::cmd/diff?page={quote(title,safe='')})\n```diff\n{diff[0]}\n```"

						if send_message:
							if len(send_message) <= 4000:
								print(f"Send!")
								await self.discord_send(send_message,title,type)
							else:
								send_message = f"## 新規編集 ##\n[{title}](https://wikiwiki.jp/{WIKI_NAME}/{quote(title,safe='')}) が更新されました！\n内容のご確認をしてください。\n操作▶[編集](https://wikiwiki.jp/{WIKI_NAME}/::cmd/edit?page={quote(title,safe='')})　[添付](https://wikiwiki.jp/{WIKI_NAME}/::cmd/attach?page={quote(title,safe='')})　[差分](https://wikiwiki.jp/{WIKI_NAME}/::cmd/diff?page={quote(title,safe='')})\n```diff\n! [送信文字数が4000を超えるため非表示となっています]\n! [確認するには、操作の「差分」をご利用ください]\n```"
								await self.discord_send(send_message,title,type)
		else:
			print(f"RSSフィードの取得に失敗しました。Status Code：{response.status_code}")

	async def run_periodically(self):
		try:
			while True:
				await self.wikiwiki_rss()
				await asyncio.sleep(60)
		except asyncio.CancelledError:
			print("バックグラウンドタスクがキャンセルされました。")

BOT_TOKEN = config.BOT_TOKEN
CHANNEL_ID = int(config.CHANNEL_ID)
WIKI_NAME = config.WIKI_NAME

print(f"チャンネルID: {CHANNEL_ID}")

intents = discord.Intents.default()
intents.message_content = True 

client = MyClient(intents = intents)

try:
	client.run(BOT_TOKEN)
except Exception as e:
	print(f"エラーが発生しました: {e}")