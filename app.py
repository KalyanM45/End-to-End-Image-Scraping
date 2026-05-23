from flask import Flask, render_template, request,jsonify
from flask_cors import CORS,cross_origin
import requests
from bs4 import BeautifulSoup
from urllib.request import urlopen as uReq
import logging
import pymongo
logging.basicConfig(filename="scrapper.log" , level=logging.INFO)
import os

app = Flask(__name__) # initialising the flask app with the name 'app'  

@app.route("/", methods = ['GET'])
def homepage():
    return render_template("index.html")

@app.route("/review" , methods = ['POST' , 'GET'])
def index():
    if request.method == 'POST':
                try:
                        # query to search for images
                        query = request.form['content'].replace(" ", "")

                        # directory to store downloaded images
                        save_directory = "images/"

                        # create the directory if it doesn't exist
                        if not os.path.exists(save_directory):
                                os.makedirs(save_directory)

                        # fake user agent to avoid getting blocked by Google
                        headers = {
                                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/58.0.3029.110 Safari/537.36"
                        }

                        # fetch the search results page
                        response = requests.get(
                                f"https://www.bing.com/images/search?q={query}",
                                headers=headers,
                                timeout=10,
                        )

                        # parse the HTML using BeautifulSoup
                        soup = BeautifulSoup(response.content, "html.parser")

                        # find all img tags
                        image_tags = soup.find_all("img")

                        image_urls = []
                        for image_tag in image_tags:
                                image_url = image_tag.get("data-src") or image_tag.get("src")
                                if image_url and image_url.startswith("http"):
                                        image_urls.append(image_url)

                        if not image_urls:
                                logging.info(
                                        "No images found. status=%s snippet=%r",
                                        response.status_code,
                                        response.text[:500],
                                )
                                return "No images found for that query. Please try a different search term."

                        # download each image and save it to the specified directory
                        img_data = []
                        for index, image_url in enumerate(image_urls):

                                # send a request to the image URL and save the image
                                image_data = requests.get(image_url).content
                                mydict = {"Index": index, "Image": image_data}
                                img_data.append(mydict)
                                with open(
                                        os.path.join(save_directory, f"{query}_{index}.jpg"),
                                        "wb",
                                ) as f:
                                        f.write(image_data)
                        mongo_uri = os.getenv("MONGO_URI")
                        if mongo_uri:
                                client = pymongo.MongoClient(mongo_uri)
                                db = client['image_scrap']
                                review_col = db['image_scrap_data']
                                review_col.insert_many(img_data)
                        else:
                                logging.info("MONGO_URI not set; skipping MongoDB insert")

                        return "Images downloaded successfully, check your folder"
                except Exception as e:
                        logging.info(e)
                        return 'Something is wrong, please try again!'

    else:
        return render_template('index.html')


if __name__ == "__main__":
    app.run(host='0.0.0.0', port=8000, debug=True)
