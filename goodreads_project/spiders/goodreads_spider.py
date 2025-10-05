import scrapy

class GoodreadsSpider(scrapy.Spider):
    name = 'goodreads_spider'
    allowed_domains = ['goodreads.com']
    start_urls = [
        'https://www.goodreads.com/list/show/1.Best_Books_Ever?page=1'
    ]
    
    def __init__(self, limit=1000, *args, **kwargs):
        super(GoodreadsSpider, self).__init__(*args, **kwargs)
        self.limit = limit
        self.count = 0

    def parse(self, response):
        books = response.css('tr[itemtype="http://schema.org/Book"]')

        for book in books:
            if self.count >= self.limit:
                return  # Dừng khi đủ 1000 dòng dữ liệu

            rank = book.css('td.number::text').get()
            title = book.css('a.bookTitle span::text').get()
            author = book.css('a.authorName span::text').get()

            score_text = book.css('span.smallText a::text').re_first(
                r'score: ([\d,]+)')
            score = score_text if score_text else 'Not Available'

            book_link = response.urljoin(
                book.css('a.bookTitle::attr(href)').get())
            yield scrapy.Request(book_link, callback=self.parse_book_details, meta={
                'rank': rank,
                'title': title,
                'author': author,
                'score': score
            })

            self.count += 1

        # Phân trang - Tìm liên kết đến trang tiếp theo
        next_page = response.css(
            'div.pagination a.next_page::attr(href)').get()
        if next_page and self.count < self.limit:
            next_page_url = response.urljoin(next_page)
            yield scrapy.Request(next_page_url, callback=self.parse)

    def parse_book_details(self, response):
        rank = response.meta['rank']
        title = response.meta['title']
        author = response.meta['author']
        score = response.meta['score']

        rating = response.css('div.RatingStatistics__rating::text').get()
        if rating:
            rating = rating.strip()

        number_of_ratings = response.css(
            'span[data-testid="ratingsCount"]::text').re_first(r'([\d,]+)')
        date = response.css('p[data-testid="publicationInfo"]::text').get()
        description = response.css(
            'div.DetailsLayoutRightParagraph__widthConstrained span.Formatted::text').get()
        reviews = response.css(
            'span[data-testid="reviewsCount"]::text').re_first(r'([\d,]+)')

        page_format = response.css('p[data-testid="pagesFormat"]::text').get()
        if page_format:
            pages, cover_type = page_format.split(',', 1)
            pages = pages.split()[0].strip()
            cover_type = cover_type.strip()
        else:
            pages = None
            cover_type = None

        yield {
            'Rank': rank,
            'Title': title,
            'Author': author,
            'Rating': rating,
            'Number of Ratings': number_of_ratings,
            'Date': date,
            'Description': description,
            'Reviews': reviews,
            'Pages': pages,
            'Cover Type': cover_type,
            'Score': score
        }
