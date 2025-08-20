# Mobile SDKs for NewsCatcher API

## Overview
Native mobile SDKs for iOS (Swift) and Android (Kotlin) with platform-specific optimizations, offline caching, background sync, push notifications for breaking news, and seamless integration with mobile app development workflows.

## iOS SDK (Swift)

### Core Client Implementation
```swift
import Foundation
import Combine
import Network

@available(iOS 13.0, *)
public class NewsCatcherClient: ObservableObject {
    private let apiKey: String
    private let baseURL: URL
    private let session: URLSession
    private let rateLimiter: RateLimiter
    private let cache: ResponseCache
    private let networkMonitor: NWPathMonitor
    private var cancellables = Set<AnyCancellable>()
    
    @Published public var isOnline: Bool = true
    @Published public var networkStatus: NetworkStatus = .unknown
    
    public init(apiKey: String, 
                baseURL: String = "https://api.newscatcher.com/v2",
                cacheEnabled: Bool = true) {
        self.apiKey = apiKey
        self.baseURL = URL(string: baseURL)!
        
        // Configure URLSession
        let config = URLSessionConfiguration.default
        config.timeoutIntervalForRequest = 30
        config.timeoutIntervalForResource = 60
        config.waitsForConnectivity = true
        config.httpMaximumConnectionsPerHost = 5
        
        self.session = URLSession(configuration: config)
        self.rateLimiter = RateLimiter(requestsPerSecond: 10, burstSize: 50)
        self.cache = ResponseCache(enabled: cacheEnabled)
        
        // Setup network monitoring
        self.networkMonitor = NWPathMonitor()
        self.setupNetworkMonitoring()
    }
    
    deinit {
        networkMonitor.cancel()
    }
    
    private func setupNetworkMonitoring() {
        networkMonitor.pathUpdateHandler = { [weak self] path in
            DispatchQueue.main.async {
                self?.isOnline = path.status == .satisfied
                self?.networkStatus = NetworkStatus(path: path)
            }
        }
        
        let queue = DispatchQueue(label: "NetworkMonitor")
        networkMonitor.start(queue: queue)
    }
    
    // MARK: - Public API Methods
    
    /**
     * Search for articles with comprehensive filtering
     */
    public func search(params: SearchParams) -> AnyPublisher<SearchResponse, NewsCatcherError> {
        return makeRequest(endpoint: "/search", method: "GET", parameters: params.toDictionary())
            .decode(type: SearchResponse.self, decoder: JSONDecoder.newsCatcherDecoder)
            .mapError { error in
                if let newsCatcherError = error as? NewsCatcherError {
                    return newsCatcherError
                }
                return NewsCatcherError.networkError(error.localizedDescription)
            }
            .eraseToAnyPublisher()
    }
    
    /**
     * Get latest headlines
     */
    public func getLatestHeadlines(params: HeadlinesParams? = nil) -> AnyPublisher<HeadlinesResponse, NewsCatcherError> {
        let parameters = params?.toDictionary() ?? [:]
        
        return makeRequest(endpoint: "/latest_headlines", method: "GET", parameters: parameters)
            .decode(type: HeadlinesResponse.self, decoder: JSONDecoder.newsCatcherDecoder)
            .mapError { NewsCatcherError.decodingError($0.localizedDescription) }
            .eraseToAnyPublisher()
    }
    
    /**
     * Get available news sources
     */
    public func getSources(params: SourcesParams? = nil) -> AnyPublisher<SourcesResponse, NewsCatcherError> {
        let parameters = params?.toDictionary() ?? [:]
        
        return makeRequest(endpoint: "/sources", method: "GET", parameters: parameters)
            .decode(type: SourcesResponse.self, decoder: JSONDecoder.newsCatcherDecoder)
            .mapError { NewsCatcherError.decodingError($0.localizedDescription) }
            .eraseToAnyPublisher()
    }
    
    /**
     * Get article by ID with caching
     */
    public func getArticle(id: String) -> AnyPublisher<Article, NewsCatcherError> {
        let cacheKey = "article_\(id)"
        
        // Check cache first
        if let cachedArticle: Article = cache.get(key: cacheKey) {
            return Just(cachedArticle)
                .setFailureType(to: NewsCatcherError.self)
                .eraseToAnyPublisher()
        }
        
        return makeRequest(endpoint: "/articles/\(id)", method: "GET")
            .decode(type: Article.self, decoder: JSONDecoder.newsCatcherDecoder)
            .handleEvents(receiveOutput: { [weak self] article in
                self?.cache.set(key: cacheKey, value: article)
            })
            .mapError { NewsCatcherError.decodingError($0.localizedDescription) }
            .eraseToAnyPublisher()
    }
    
    // MARK: - Private Helper Methods
    
    private func makeRequest(endpoint: String, 
                           method: String, 
                           parameters: [String: Any] = [:]) -> AnyPublisher<Data, Error> {
        
        return Future<Data, Error> { [weak self] promise in
            guard let self = self else {
                promise(.failure(NewsCatcherError.clientError("Client deallocated")))
                return
            }
            
            Task {
                do {
                    // Apply rate limiting
                    await self.rateLimiter.waitIfNeeded()
                    
                    // Build URL
                    var components = URLComponents(url: self.baseURL.appendingPathComponent(endpoint), 
                                                 resolvingAgainstBaseURL: false)!
                    
                    if method == "GET" && !parameters.isEmpty {
                        components.queryItems = parameters.map { key, value in
                            URLQueryItem(name: key, value: String(describing: value))
                        }
                    }
                    
                    guard let url = components.url else {
                        promise(.failure(NewsCatcherError.invalidURL))
                        return
                    }
                    
                    // Create request
                    var request = URLRequest(url: url)
                    request.httpMethod = method
                    request.setValue("Bearer \(self.apiKey)", forHTTPHeaderField: "Authorization")
                    request.setValue("NewsCatcher-iOS-SDK/1.0.0", forHTTPHeaderField: "User-Agent")
                    request.setValue("application/json", forHTTPHeaderField: "Content-Type")
                    
                    // Add body for POST requests
                    if method != "GET" && !parameters.isEmpty {
                        request.httpBody = try JSONSerialization.data(withJSONObject: parameters)
                    }
                    
                    // Make request with retry logic
                    let result = await self.makeRequestWithRetry(request: request)
                    promise(result)
                    
                } catch {
                    promise(.failure(error))
                }
            }
        }
        .eraseToAnyPublisher()
    }
    
    private func makeRequestWithRetry(request: URLRequest, 
                                    attempt: Int = 0) async -> Result<Data, Error> {
        
        do {
            let (data, response) = try await session.data(for: request)
            
            guard let httpResponse = response as? HTTPURLResponse else {
                return .failure(NewsCatcherError.invalidResponse)
            }
            
            // Handle HTTP errors
            switch httpResponse.statusCode {
            case 200...299:
                return .success(data)
                
            case 401, 403:
                return .failure(NewsCatcherError.authenticationError)
                
            case 400:
                let errorMessage = String(data: data, encoding: .utf8) ?? "Bad Request"
                return .failure(NewsCatcherError.validationError(errorMessage))
                
            case 429:
                let retryAfter = httpResponse.value(forHTTPHeaderField: "Retry-After") ?? "60"
                
                if attempt < 3 {
                    await Task.sleep(nanoseconds: UInt64((Int(retryAfter) ?? 60) * 1_000_000_000))
                    return await makeRequestWithRetry(request: request, attempt: attempt + 1)
                } else {
                    return .failure(NewsCatcherError.rateLimitExceeded(Int(retryAfter) ?? 60))
                }
                
            case 500...599:
                if attempt < 3 {
                    let backoffTime = min(1000 * Int(pow(2.0, Double(attempt))), 10000)
                    await Task.sleep(nanoseconds: UInt64(backoffTime * 1_000_000))
                    return await makeRequestWithRetry(request: request, attempt: attempt + 1)
                } else {
                    return .failure(NewsCatcherError.serverError(httpResponse.statusCode))
                }
                
            default:
                let errorMessage = String(data: data, encoding: .utf8) ?? "Unknown error"
                return .failure(NewsCatcherError.httpError(httpResponse.statusCode, errorMessage))
            }
            
        } catch {
            // Handle network errors with retry
            if attempt < 3 && isRetryableError(error) {
                let backoffTime = min(1000 * Int(pow(2.0, Double(attempt))), 10000)
                await Task.sleep(nanoseconds: UInt64(backoffTime * 1_000_000))
                return await makeRequestWithRetry(request: request, attempt: attempt + 1)
            }
            
            return .failure(NewsCatcherError.networkError(error.localizedDescription))
        }
    }
    
    private func isRetryableError(_ error: Error) -> Bool {
        if let urlError = error as? URLError {
            return urlError.code == .networkConnectionLost ||
                   urlError.code == .notConnectedToInternet ||
                   urlError.code == .timedOut ||
                   urlError.code == .cannotConnectToHost
        }
        return false
    }
}
```

### iOS Data Models
```swift
// MARK: - Core Data Models
public struct Article: Codable, Identifiable, Hashable {
    public let id = UUID()
    public let title: String
    public let link: String
    public let publishedDate: Date?
    public let author: String?
    public let cleanURL: String?
    public let excerpt: String?
    public let summary: String?
    public let rights: String?
    public let rank: Int?
    public let topic: String?
    public let country: String?
    public let language: String?
    public let authors: [String]?
    public let media: String?
    public let isOpinion: Bool?
    public let twitterAccount: String?
    public let score: Double?
    public let articleId: String?
    public let sentiment: Sentiment?
    public let sentimentScore: Double?
    public let entities: EntityExtractionResult?
    public let clusterID: String?
    
    enum CodingKeys: String, CodingKey {
        case title, link, author, excerpt, summary, rights, rank, topic
        case country, language, authors, media, score
        case publishedDate = "published_date"
        case cleanURL = "clean_url"
        case isOpinion = "is_opinion"
        case twitterAccount = "twitter_account"
        case articleId = "_id"
        case sentimentScore = "sentiment_score"
        case clusterID = "cluster_id"
        case sentiment, entities
    }
    
    public func hash(into hasher: inout Hasher) {
        hasher.combine(articleId ?? link)
    }
    
    public static func == (lhs: Article, rhs: Article) -> Bool {
        return lhs.articleId == rhs.articleId || lhs.link == rhs.link
    }
}

public enum Sentiment: String, Codable, CaseIterable {
    case positive, negative, neutral
    
    public var emoji: String {
        switch self {
        case .positive: return "😊"
        case .negative: return "😞"
        case .neutral: return "😐"
        }
    }
    
    public var color: UIColor {
        switch self {
        case .positive: return .systemGreen
        case .negative: return .systemRed
        case .neutral: return .systemGray
        }
    }
}

public struct SearchParams: Codable {
    public let q: String
    public var searchIn: SearchScope?
    public var sources: [String]?
    public var notSources: [String]?
    public var languages: [String]?
    public var countries: [String]?
    public var fromDate: Date?
    public var toDate: Date?
    public var sortBy: SortOption?
    public var rankedOnly: Bool?
    public var isHeadline: Bool?
    public var isOpinion: Bool?
    public var pageSize: Int?
    public var page: Int?
    public var includeNLPData: Bool?
    
    public init(query: String) {
        self.q = query
    }
    
    public func toDictionary() -> [String: Any] {
        var dict: [String: Any] = ["q": q]
        
        if let searchIn = searchIn {
            dict["search_in"] = searchIn.rawValue
        }
        
        if let sources = sources, !sources.isEmpty {
            dict["sources"] = sources.joined(separator: ",")
        }
        
        if let notSources = notSources, !notSources.isEmpty {
            dict["not_sources"] = notSources.joined(separator: ",")
        }
        
        if let languages = languages, !languages.isEmpty {
            dict["lang"] = languages.joined(separator: ",")
        }
        
        if let countries = countries, !countries.isEmpty {
            dict["countries"] = countries.joined(separator: ",")
        }
        
        if let fromDate = fromDate {
            dict["from"] = DateFormatter.newsCatcherFormatter.string(from: fromDate)
        }
        
        if let toDate = toDate {
            dict["to"] = DateFormatter.newsCatcherFormatter.string(from: toDate)
        }
        
        if let sortBy = sortBy {
            dict["sort_by"] = sortBy.rawValue
        }
        
        if let rankedOnly = rankedOnly {
            dict["ranked_only"] = rankedOnly
        }
        
        if let isHeadline = isHeadline {
            dict["is_headline"] = isHeadline
        }
        
        if let isOpinion = isOpinion {
            dict["is_opinion"] = isOpinion
        }
        
        if let pageSize = pageSize {
            dict["page_size"] = pageSize
        }
        
        if let page = page {
            dict["page"] = page
        }
        
        if let includeNLPData = includeNLPData {
            dict["include_nlp_data"] = includeNLPData
        }
        
        return dict
    }
}

public enum SearchScope: String, Codable, CaseIterable {
    case title = "title"
    case content = "content"
    case titleContent = "title_content"
}

public enum SortOption: String, Codable, CaseIterable {
    case relevancy = "relevancy"
    case date = "date"
    case rank = "rank"
}
```

### Advanced Search Builder for iOS
```swift
@available(iOS 13.0, *)
public class NewsSearchBuilder: ObservableObject {
    private var params: SearchParams
    private let client: NewsCatcherClient
    
    @Published public var isLoading = false
    @Published public var error: NewsCatcherError?
    @Published public var results: SearchResponse?
    
    public init(client: NewsCatcherClient, query: String) {
        self.client = client
        self.params = SearchParams(query: query)
    }
    
    @discardableResult
    public func fromSources(_ sources: [String]) -> NewsSearchBuilder {
        params.sources = sources
        return self
    }
    
    @discardableResult
    public func excludeSources(_ sources: [String]) -> NewsSearchBuilder {
        params.notSources = sources
        return self
    }
    
    @discardableResult
    public func inLanguages(_ languages: [String]) -> NewsSearchBuilder {
        params.languages = languages
        return self
    }
    
    @discardableResult
    public func fromCountries(_ countries: [String]) -> NewsSearchBuilder {
        params.countries = countries
        return self
    }
    
    @discardableResult
    public func dateRange(from: Date, to: Date? = nil) -> NewsSearchBuilder {
        params.fromDate = from
        params.toDate = to
        return self
    }
    
    @discardableResult
    public func lastDays(_ days: Int) -> NewsSearchBuilder {
        let fromDate = Calendar.current.date(byAdding: .day, value: -days, to: Date()) ?? Date()
        params.fromDate = fromDate
        return self
    }
    
    @discardableResult
    public func sortBy(_ option: SortOption) -> NewsSearchBuilder {
        params.sortBy = option
        return self
    }
    
    @discardableResult
    public func pageSize(_ size: Int) -> NewsSearchBuilder {
        params.pageSize = min(size, 100) // API limit
        return self
    }
    
    @discardableResult
    public func headlinesOnly(_ headlinesOnly: Bool = true) -> NewsSearchBuilder {
        params.isHeadline = headlinesOnly
        return self
    }
    
    @discardableResult
    public func includeNLP(_ include: Bool = true) -> NewsSearchBuilder {
        params.includeNLPData = include
        return self
    }
    
    /**
     * Execute search and update published properties
     */
    public func execute() {
        isLoading = true
        error = nil
        
        client.search(params: params)
            .receive(on: DispatchQueue.main)
            .sink(
                receiveCompletion: { [weak self] completion in
                    self?.isLoading = false
                    if case .failure(let error) = completion {
                        self?.error = error
                    }
                },
                receiveValue: { [weak self] response in
                    self?.results = response
                }
            )
            .store(in: &cancellables)
    }
    
    /**
     * Execute search and return publisher for custom handling
     */
    public func executePublisher() -> AnyPublisher<SearchResponse, NewsCatcherError> {
        return client.search(params: params)
    }
}
```

### iOS Background Sync and Caching
```swift
import BackgroundTasks

@available(iOS 13.0, *)
public class NewsBackgroundSync: ObservableObject {
    private let client: NewsCatcherClient
    private let coreDataManager: CoreDataManager
    private let notificationManager: NotificationManager
    
    @Published public var lastSyncDate: Date?
    @Published public var syncStatus: SyncStatus = .idle
    
    public init(client: NewsCatcherClient) {
        self.client = client
        self.coreDataManager = CoreDataManager()
        self.notificationManager = NotificationManager()
        
        setupBackgroundTasks()
    }
    
    private func setupBackgroundTasks() {
        // Register background app refresh task
        BGTaskScheduler.shared.register(
            forTaskWithIdentifier: "com.newscatcher.background-sync",
            using: nil
        ) { [weak self] task in
            self?.handleBackgroundSync(task: task as! BGAppRefreshTask)
        }
    }
    
    public func scheduleBackgroundSync() {
        let request = BGAppRefreshTaskRequest(identifier: "com.newscatcher.background-sync")
        request.earliestBeginDate = Date(timeIntervalSinceNow: 15 * 60) // 15 minutes
        
        try? BGTaskScheduler.shared.submit(request)
    }
    
    private func handleBackgroundSync(task: BGAppRefreshTask) {
        syncStatus = .syncing
        
        task.expirationHandler = {
            task.setTaskCompleted(success: false)
            DispatchQueue.main.async {
                self.syncStatus = .failed
            }
        }
        
        Task {
            do {
                await performBackgroundSync()
                
                DispatchQueue.main.async {
                    self.syncStatus = .completed
                    self.lastSyncDate = Date()
                }
                
                task.setTaskCompleted(success: true)
                
                // Schedule next sync
                scheduleBackgroundSync()
                
            } catch {
                DispatchQueue.main.async {
                    self.syncStatus = .failed
                }
                task.setTaskCompleted(success: false)
            }
        }
    }
    
    private func performBackgroundSync() async {
        // Sync latest headlines for user's interests
        let savedInterests = coreDataManager.getUserInterests()
        
        for interest in savedInterests {
            do {
                // Get latest articles for this interest
                let searchParams = SearchParams(query: interest.query)
                searchParams.pageSize = 20
                searchParams.lastDays(1) // Only last day for background sync
                
                let response = try await client.search(params: searchParams).async()
                
                // Save articles to Core Data
                let newArticles = response.articles.filter { article in
                    !coreDataManager.articleExists(url: article.link)
                }
                
                if !newArticles.isEmpty {
                    coreDataManager.saveArticles(newArticles)
                    
                    // Send notification for breaking news
                    if let breakingNews = newArticles.first(where: { $0.isBreaking }) {
                        await notificationManager.sendBreakingNewsNotification(article: breakingNews)
                    }
                }
                
            } catch {
                print("Background sync failed for interest \(interest.query): \(error)")
            }
        }
    }
}

public enum SyncStatus {
    case idle
    case syncing
    case completed
    case failed
}
```

## Android SDK (Kotlin)

### Core Client Implementation
```kotlin
package com.newscatcher.sdk

import kotlinx.coroutines.*
import kotlinx.coroutines.flow.*
import retrofit2.*
import retrofit2.converter.gson.GsonConverterFactory
import okhttp3.*
import okhttp3.logging.HttpLoggingInterceptor
import java.util.concurrent.TimeUnit

class NewsCatcherClient private constructor(
    private val apiKey: String,
    private val baseUrl: String = "https://api.newscatcher.com/v2",
    private val timeout: Long = 30,
    private val maxRetries: Int = 3,
    private val rateLimitConfig: RateLimitConfig = RateLimitConfig()
) {
    
    private val rateLimiter = RateLimiter(rateLimitConfig)
    private val cache = ResponseCache()
    private val networkMonitor = NetworkMonitor()
    
    private val okHttpClient = OkHttpClient.Builder()
        .connectTimeout(timeout, TimeUnit.SECONDS)
        .readTimeout(timeout, TimeUnit.SECONDS)
        .writeTimeout(timeout, TimeUnit.SECONDS)
        .addInterceptor(AuthInterceptor(apiKey))
        .addInterceptor(RateLimitInterceptor(rateLimiter))
        .addInterceptor(RetryInterceptor(maxRetries))
        .addInterceptor(CacheInterceptor(cache))
        .addInterceptor(
            HttpLoggingInterceptor().apply {
                level = if (BuildConfig.DEBUG) {
                    HttpLoggingInterceptor.Level.BODY
                } else {
                    HttpLoggingInterceptor.Level.NONE
                }
            }
        )
        .build()
    
    private val retrofit = Retrofit.Builder()
        .baseUrl(baseUrl)
        .client(okHttpClient)
        .addConverterFactory(GsonConverterFactory.create(createGson()))
        .build()
    
    private val apiService = retrofit.create(NewsCatcherApiService::class.java)
    
    companion object {
        fun create(apiKey: String, config: ClientConfig = ClientConfig()): NewsCatcherClient {
            return NewsCatcherClient(
                apiKey = apiKey,
                baseUrl = config.baseUrl,
                timeout = config.timeout,
                maxRetries = config.maxRetries,
                rateLimitConfig = config.rateLimitConfig
            )
        }
    }
    
    /**
     * Search for articles with comprehensive filtering
     */
    suspend fun search(params: SearchParams): Result<SearchResponse> = withContext(Dispatchers.IO) {
        try {
            val response = apiService.search(params.toQueryMap())
            Result.success(response)
        } catch (exception: Exception) {
            Result.failure(handleException(exception))
        }
    }
    
    /**
     * Search articles as Flow for reactive programming
     */
    fun searchFlow(params: SearchParams): Flow<SearchResponse> = flow {
        val result = search(params)
        result.fold(
            onSuccess = { emit(it) },
            onFailure = { throw it }
        )
    }.flowOn(Dispatchers.IO)
    
    /**
     * Get latest headlines
     */
    suspend fun getLatestHeadlines(params: HeadlinesParams? = null): Result<HeadlinesResponse> = 
        withContext(Dispatchers.IO) {
            try {
                val queryMap = params?.toQueryMap() ?: emptyMap()
                val response = apiService.getLatestHeadlines(queryMap)
                Result.success(response)
            } catch (exception: Exception) {
                Result.failure(handleException(exception))
            }
        }
    
    /**
     * Get available news sources
     */
    suspend fun getSources(params: SourcesParams? = null): Result<SourcesResponse> = 
        withContext(Dispatchers.IO) {
            try {
                val queryMap = params?.toQueryMap() ?: emptyMap()
                val response = apiService.getSources(queryMap)
                Result.success(response)
            } catch (exception: Exception) {
                Result.failure(handleException(exception))
            }
        }
    
    /**
     * Bulk search with concurrent execution
     */
    suspend fun bulkSearch(queries: List<String>, baseParams: SearchParams? = null): List<SearchResponse> =
        withContext(Dispatchers.IO) {
            queries.map { query ->
                async {
                    val searchParams = baseParams?.copy(q = query) ?: SearchParams(q = query)
                    search(searchParams).getOrNull()
                }
            }.awaitAll().filterNotNull()
        }
    
    /**
     * Get paginated results as Flow
     */
    fun getAllResults(params: SearchParams, maxArticles: Int = 1000): Flow<Article> = flow {
        var currentPage = 1
        var totalCollected = 0
        val pageSize = minOf(100, maxArticles) // API limit
        
        while (totalCollected < maxArticles) {
            val searchParams = params.copy(page = currentPage, pageSize = pageSize)
            val result = search(searchParams)
            
            result.fold(
                onSuccess = { response ->
                    response.articles.forEach { article ->
                        if (totalCollected < maxArticles) {
                            emit(article)
                            totalCollected++
                        }
                    }
                    
                    if (response.articles.isEmpty() || currentPage >= response.totalPages) {
                        return@flow
                    }
                    
                    currentPage++
                    delay(100) // Rate limiting
                },
                onFailure = { error ->
                    throw error
                }
            )
        }
    }.flowOn(Dispatchers.IO)
    
    private fun handleException(exception: Exception): NewsCatcherException {
        return when (exception) {
            is HttpException -> {
                when (exception.code()) {
                    401, 403 -> AuthenticationException("Invalid API key or insufficient permissions")
                    400 -> ValidationException("Invalid request parameters: ${exception.message()}")
                    429 -> {
                        val retryAfter = exception.response()?.headers()?.get("Retry-After")?.toIntOrNull() ?: 60
                        RateLimitException("Rate limit exceeded", retryAfter)
                    }
                    in 500..599 -> ServerException("Server error: ${exception.code()}")
                    else -> ApiException("HTTP error: ${exception.code()}")
                }
            }
            is java.net.UnknownHostException -> NetworkException("No internet connection")
            is java.net.SocketTimeoutException -> TimeoutException("Request timeout")
            else -> NetworkException("Network error: ${exception.message}")
        }
    }
}
```

### Android Background Services
```kotlin
class NewsBackgroundService : CoroutineWorker(context, params) {
    
    companion object {
        const val WORK_NAME = "news_background_sync"
        const val NOTIFICATION_CHANNEL_ID = "news_updates"
    }
    
    override suspend fun doWork(): Result = withContext(Dispatchers.IO) {
        try {
            val client = NewsCatcherClient.create(
                apiKey = getApiKey()
            )
            
            // Get user's saved searches/interests
            val userInterests = getUserInterests()
            
            for (interest in userInterests) {
                try {
                    syncInterest(client, interest)
                } catch (e: Exception) {
                    Timber.e(e, "Failed to sync interest: ${interest.query}")
                }
            }
            
            // Update last sync time
            updateLastSyncTime()
            
            Result.success()
            
        } catch (e: Exception) {
            Timber.e(e, "Background sync failed")
            Result.retry()
        }
    }
    
    private suspend fun syncInterest(client: NewsCatcherClient, interest: UserInterest) {
        val params = SearchParams(query = interest.query).apply {
            pageSize = 20
            fromDate = Date().apply { 
                time -= TimeUnit.DAYS.toMillis(1) // Last 24 hours
            }
            includeNLPData = true
        }
        
        val result = client.search(params)
        
        result.fold(
            onSuccess = { response ->
                val newArticles = response.articles.filter { article ->
                    !isArticleCached(article.link)
                }
                
                if (newArticles.isNotEmpty()) {
                    // Save to local database
                    saveArticlesToDatabase(newArticles, interest)
                    
                    // Send notification for breaking news
                    newArticles.find { it.isBreaking }?.let { breakingArticle ->
                        sendBreakingNewsNotification(breakingArticle)
                    }
                    
                    // Update user's interest statistics
                    updateInterestStats(interest, newArticles.size)
                }
            },
            onFailure = { error ->
                Timber.e("Failed to sync interest ${interest.query}: $error")
            }
        )
    }
    
    private fun sendBreakingNewsNotification(article: Article) {
        val notificationManager = NotificationManagerCompat.from(applicationContext)
        
        val intent = Intent(applicationContext, MainActivity::class.java).apply {
            putExtra("article_url", article.link)
            flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TASK
        }
        
        val pendingIntent = PendingIntent.getActivity(
            applicationContext, 0, intent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )
        
        val notification = NotificationCompat.Builder(applicationContext, NOTIFICATION_CHANNEL_ID)
            .setSmallIcon(R.drawable.ic_news)
            .setContentTitle("Breaking News")
            .setContentText(article.title)
            .setStyle(NotificationCompat.BigTextStyle().bigText(article.excerpt))
            .setPriority(NotificationCompat.PRIORITY_HIGH)
            .setContentIntent(pendingIntent)
            .setAutoCancel(true)
            .build()
        
        notificationManager.notify(System.currentTimeMillis().toInt(), notification)
    }
}

// Work manager setup
class NewsWorkManager {
    
    fun schedulePeriodicSync(context: Context) {
        val constraints = Constraints.Builder()
            .setRequiredNetworkType(NetworkType.CONNECTED)
            .setRequiresBatteryNotLow(true)
            .build()
        
        val periodicSyncRequest = PeriodicWorkRequestBuilder<NewsBackgroundService>(
            repeatInterval = 4,
            repeatIntervalTimeUnit = TimeUnit.HOURS
        )
            .setConstraints(constraints)
            .setBackoffCriteria(
                BackoffPolicy.EXPONENTIAL,
                PeriodicWorkRequest.MIN_BACKOFF_DELAY_MILLIS,
                TimeUnit.MILLISECONDS
            )
            .build()
        
        WorkManager.getInstance(context).enqueueUniquePeriodicWork(
            NewsBackgroundService.WORK_NAME,
            ExistingPeriodicWorkPolicy.KEEP,
            periodicSyncRequest
        )
    }
}
```

### Real-Time Streaming for Android
```kotlin
class NewsStreamManager(
    private val apiKey: String,
    private val scope: CoroutineScope = GlobalScope
) {
    
    private var webSocket: WebSocket? = null
    private val okHttpClient = OkHttpClient.Builder()
        .readTimeout(0, TimeUnit.MILLISECONDS) // Keep connection alive
        .build()
    
    private val _articleFlow = MutableSharedFlow<Article>(replay = 0)
    val articleFlow: SharedFlow<Article> = _articleFlow.asSharedFlow()
    
    private val _connectionState = MutableStateFlow(ConnectionState.DISCONNECTED)
    val connectionState: StateFlow<ConnectionState> = _connectionState.asStateFlow()
    
    fun startStreaming(params: StreamParams) {
        if (webSocket != null) {
            stopStreaming()
        }
        
        val request = Request.Builder()
            .url("wss://api.newscatcher.com/v2/stream")
            .addHeader("Authorization", "Bearer $apiKey")
            .build()
        
        webSocket = okHttpClient.newWebSocket(request, object : WebSocketListener() {
            override fun onOpen(webSocket: WebSocket, response: Response) {
                _connectionState.value = ConnectionState.CONNECTED
                
                // Send subscription message
                val subscription = buildJsonObject {
                    put("action", "subscribe")
                    put("q", params.query)
                    params.sources?.let { put("sources", it) }
                    params.countries?.let { put("countries", it) }
                    params.language?.let { put("lang", it) }
                }
                
                webSocket.send(subscription.toString())
            }
            
            override fun onMessage(webSocket: WebSocket, text: String) {
                scope.launch {
                    try {
                        val message = Json.decodeFromString<StreamMessage>(text)
                        
                        when (message.type) {
                            "article" -> {
                                message.article?.let { article ->
                                    _articleFlow.emit(article)
                                }
                            }
                            "error" -> {
                                _connectionState.value = ConnectionState.ERROR
                            }
                        }
                    } catch (e: Exception) {
                        Timber.e(e, "Failed to parse stream message")
                    }
                }
            }
            
            override fun onFailure(webSocket: WebSocket, t: Throwable, response: Response?) {
                _connectionState.value = ConnectionState.ERROR
                
                // Attempt reconnection with exponential backoff
                scope.launch {
                    delay(calculateBackoffDelay())
                    if (_connectionState.value == ConnectionState.ERROR) {
                        startStreaming(params)
                    }
                }
            }
            
            override fun onClosing(webSocket: WebSocket, code: Int, reason: String) {
                _connectionState.value = ConnectionState.DISCONNECTING
            }
            
            override fun onClosed(webSocket: WebSocket, code: Int, reason: String) {
                _connectionState.value = ConnectionState.DISCONNECTED
            }
        })
    }
    
    fun stopStreaming() {
        webSocket?.close(1000, "Manual close")
        webSocket = null
        _connectionState.value = ConnectionState.DISCONNECTED
    }
    
    private fun calculateBackoffDelay(): Long {
        // Exponential backoff: 1s, 2s, 4s, 8s, max 30s
        val attempt = _connectionState.value.reconnectAttempt
        return minOf(1000L * (1 shl attempt), 30000L)
    }
}

enum class ConnectionState(val reconnectAttempt: Int = 0) {
    DISCONNECTED,
    CONNECTING,
    CONNECTED,
    DISCONNECTING,
    ERROR(1),
    RECONNECTING(2)
}
```

### Android Advanced Features
```kotlin
class NewsAnalytics(private val client: NewsCatcherClient) {
    
    /**
     * Analyze search query with comprehensive metrics
     */
    suspend fun analyzeQuery(
        query: String,
        options: AnalyticsOptions = AnalyticsOptions()
    ): Flow<QueryAnalytics> = flow {
        
        val searchParams = SearchParams(
            q = query,
            includeNlpData = true,
            pageSize = 100,
            fromDate = Date().apply { 
                time -= options.timeRangeMillis 
            }
        )
        
        val result = client.search(searchParams)
        
        result.fold(
            onSuccess = { response ->
                val analytics = buildQueryAnalytics(query, response, options)
                emit(analytics)
            },
            onFailure = { error ->
                throw error
            }
        )
    }.flowOn(Dispatchers.IO)
    
    /**
     * Track trending topics over time
     */
    fun trackTrendingTopics(
        topics: List<String>,
        timeRange: TimeRange = TimeRange.WEEK
    ): Flow<TrendingAnalysis> = flow {
        
        val trendData = mutableMapOf<String, List<DailyTrendData>>()
        
        for (topic in topics) {
            val dailyData = getDailyTrendData(topic, timeRange)
            trendData[topic] = dailyData
        }
        
        val analysis = TrendingAnalysis(
            timeRange = timeRange,
            topicTrends = trendData.map { (topic, data) ->
                TopicTrend(
                    topic = topic,
                    dailyVolume = data,
                    totalMentions = data.sumOf { it.count },
                    averageSentiment = data.map { it.averageSentiment }.average(),
                    growthRate = calculateGrowthRate(data)
                )
            },
            generatedAt = Date()
        )
        
        emit(analysis)
        
    }.flowOn(Dispatchers.IO)
    
    private suspend fun getDailyTrendData(topic: String, timeRange: TimeRange): List<DailyTrendData> {
        val days = timeRange.days
        val dailyData = mutableListOf<DailyTrendData>()
        
        for (i in days - 1 downTo 0) {
            val date = Calendar.getInstance().apply {
                add(Calendar.DAY_OF_YEAR, -i)
            }.time
            
            val fromDate = date
            val toDate = Calendar.getInstance().apply {
                time = date
                add(Calendar.DAY_OF_YEAR, 1)
            }.time
            
            try {
                val params = SearchParams(
                    q = topic,
                    fromDate = fromDate,
                    toDate = toDate,
                    pageSize = 100,
                    includeNlpData = true
                )
                
                val result = client.search(params)
                
                result.fold(
                    onSuccess = { response ->
                        val avgSentiment = response.articles
                            .mapNotNull { it.sentimentScore }
                            .average()
                        
                        dailyData.add(
                            DailyTrendData(
                                date = date,
                                count = response.totalHits,
                                averageSentiment = avgSentiment
                            )
                        )
                    },
                    onFailure = {
                        dailyData.add(
                            DailyTrendData(
                                date = date,
                                count = 0,
                                averageSentiment = 0.0
                            )
                        )
                    }
                )
                
                delay(200) // Rate limiting
                
            } catch (e: Exception) {
                Timber.e(e, "Error fetching trend data for date: $date")
            }
        }
        
        return dailyData
    }
}

// Room database for offline caching
@Entity(tableName = "cached_articles")
data class CachedArticle(
    @PrimaryKey val id: String,
    val title: String,
    val link: String,
    val publishedDate: Long?,
    val author: String?,
    val cleanUrl: String?,
    val excerpt: String?,
    val summary: String?,
    val country: String?,
    val language: String?,
    val sentiment: String?,
    val sentimentScore: Double?,
    val cachedAt: Long = System.currentTimeMillis(),
    val searchQuery: String
)

@Dao
interface ArticleDao {
    @Query("SELECT * FROM cached_articles WHERE searchQuery = :query ORDER BY publishedDate DESC LIMIT :limit")
    suspend fun getArticlesForQuery(query: String, limit: Int = 50): List<CachedArticle>
    
    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertArticles(articles: List<CachedArticle>)
    
    @Query("DELETE FROM cached_articles WHERE cachedAt < :expireTime")
    suspend fun deleteExpiredArticles(expireTime: Long)
    
    @Query("SELECT COUNT(*) FROM cached_articles")
    suspend fun getCachedArticleCount(): Int
}

@Database(
    entities = [CachedArticle::class],
    version = 1,
    exportSchema = false
)
abstract class NewsDatabase : RoomDatabase() {
    abstract fun articleDao(): ArticleDao
    
    companion object {
        @Volatile
        private var INSTANCE: NewsDatabase? = null
        
        fun getDatabase(context: Context): NewsDatabase {
            return INSTANCE ?: synchronized(this) {
                val instance = Room.databaseBuilder(
                    context.applicationContext,
                    NewsDatabase::class.java,
                    "news_database"
                ).build()
                INSTANCE = instance
                instance
            }
        }
    }
}
```

### React Native Bridge
```typescript
// React Native bridge for cross-platform mobile development
import { NativeModules, NativeEventEmitter, Platform } from 'react-native';

interface NewsCatcherNativeModule {
  initialize(apiKey: string, config: NativeClientConfig): Promise<void>;
  search(params: SearchParams): Promise<SearchResponse>;
  getLatestHeadlines(params?: HeadlinesParams): Promise<HeadlinesResponse>;
  getSources(params?: SourcesParams): Promise<SourcesResponse>;
  startStreaming(params: StreamParams): Promise<void>;
  stopStreaming(): Promise<void>;
  enableBackgroundSync(enabled: boolean): Promise<void>;
  getCachedArticles(query: string): Promise<Article[]>;
}

const { NewsCatcherNative } = NativeModules as { NewsCatcherNative: NewsCatcherNativeModule };

export class NewsCatcherReactNativeClient {
  private eventEmitter: NativeEventEmitter;
  private streamSubscription: any = null;
  
  constructor() {
    this.eventEmitter = new NativeEventEmitter(NativeModules.NewsCatcherNative);
  }

  async initialize(apiKey: string, config: ReactNativeConfig = {}): Promise<void> {
    const nativeConfig: NativeClientConfig = {
      baseURL: config.baseURL || 'https://api.newscatcher.com/v2',
      timeout: config.timeout || 30000,
      cacheEnabled: config.cacheEnabled ?? true,
      backgroundSyncEnabled: config.backgroundSyncEnabled ?? false
    };

    await NewsCatcherNative.initialize(apiKey, nativeConfig);
  }

  async search(params: SearchParams): Promise<SearchResponse> {
    return NewsCatcherNative.search(params);
  }

  async getLatestHeadlines(params?: HeadlinesParams): Promise<HeadlinesResponse> {
    return NewsCatcherNative.getLatestHeadlines(params);
  }

  async getSources(params?: SourcesParams): Promise<SourcesResponse> {
    return NewsCatcherNative.getSources(params);
  }

  /**
   * Start streaming articles with event listener
   */
  startStreaming(
    params: StreamParams,
    onArticle: (article: Article) => void,
    onError?: (error: Error) => void,
    onConnectionChange?: (connected: boolean) => void
  ): void {
    
    // Listen for stream events
    this.streamSubscription = this.eventEmitter.addListener('NewsCatcherStream', (event) => {
      switch (event.type) {
        case 'article':
          onArticle(event.article);
          break;
        case 'error':
          onError?.(new Error(event.message));
          break;
        case 'connection':
          onConnectionChange?.(event.connected);
          break;
      }
    });

    // Start native streaming
    NewsCatcherNative.startStreaming(params);
  }

  stopStreaming(): void {
    if (this.streamSubscription) {
      this.streamSubscription.remove();
      this.streamSubscription = null;
    }
    NewsCatcherNative.stopStreaming();
  }

  async enableBackgroundSync(enabled: boolean): Promise<void> {
    await NewsCatcherNative.enableBackgroundSync(enabled);
  }

  /**
   * Get cached articles for offline viewing
   */
  async getCachedArticles(query: string): Promise<Article[]> {
    return NewsCatcherNative.getCachedArticles(query);
  }
}

// React hooks for easy integration
export function useNewsSearch(apiKey: string) {
  const [client] = useState(() => new NewsCatcherReactNativeClient());
  const [articles, setArticles] = useState<Article[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [hasMore, setHasMore] = useState(false);
  
  useEffect(() => {
    client.initialize(apiKey);
  }, [apiKey]);

  const search = useCallback(async (params: SearchParams) => {
    setLoading(true);
    setError(null);
    
    try {
      const response = await client.search(params);
      setArticles(response.articles);
      setHasMore(response.page < response.totalPages);
    } catch (err: any) {
      setError(err.message || 'Search failed');
    } finally {
      setLoading(false);
    }
  }, [client]);

  const loadMore = useCallback(async (params: SearchParams) => {
    if (!hasMore || loading) return;
    
    setLoading(true);
    
    try {
      const nextParams = { ...params, page: (params.page || 1) + 1 };
      const response = await client.search(nextParams);
      
      setArticles(prev => [...prev, ...response.articles]);
      setHasMore(response.page < response.totalPages);
    } catch (err: any) {
      setError(err.message || 'Failed to load more');
    } finally {
      setLoading(false);
    }
  }, [client, hasMore, loading]);

  return {
    articles,
    loading,
    error,
    hasMore,
    search,
    loadMore
  };
}

export function useNewsStream(apiKey: string) {
  const [client] = useState(() => new NewsCatcherReactNativeClient());
  const [articles, setArticles] = useState<Article[]>([]);
  const [connected, setConnected] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    client.initialize(apiKey);
  }, [apiKey]);

  const startStream = useCallback((params: StreamParams) => {
    setArticles([]);
    setError(null);
    
    client.startStreaming(
      params,
      (article) => {
        setArticles(prev => [article, ...prev.slice(0, 99)]); // Keep last 100
      },
      (err) => {
        setError(err.message);
      },
      (isConnected) => {
        setConnected(isConnected);
      }
    );
  }, [client]);

  const stopStream = useCallback(() => {
    client.stopStreaming();
    setConnected(false);
  }, [client]);

  return {
    articles,
    connected,
    error,
    startStream,
    stopStream
  };
}
```

## Research Requirements

**Mobile-Specific Patterns:**
- Study iOS background app refresh best practices and limitations
- Research Android WorkManager optimal scheduling strategies
- Investigate push notification integration with news updates
- Study mobile network optimization and offline-first patterns

**Cross-Platform Development:**
- Research React Native native module development
- Study Flutter plugin development for news APIs
- Investigate Capacitor plugin creation for hybrid apps
- Research Xamarin binding library development

**Mobile Performance:**
- Study mobile network request optimization techniques
- Research battery-efficient background processing
- Investigate image loading and caching for article thumbnails
- Study mobile database optimization (Core Data, Room)

**Platform Integration:**
- Research iOS Shortcuts app integration for news queries
- Study Android adaptive icons and notification channels
- Investigate Apple Watch complications for news updates
- Research Android Auto integration for voice news queries

## Testing Data Requirements

Store in `data/` directory:
- `data/mobile_tests/` - Mobile-specific test scenarios and mock data
- `data/offline_scenarios/` - Offline functionality test cases
- `data/background_sync_tests/` - Background processing test data
- `data/notification_tests/` - Push notification test scenarios

### iOS Testing Framework
```swift
import XCTest
import Combine
@testable import NewsCatcherSDK

@available(iOS 13.0, *)
class NewsCatcherClientTests: XCTestCase {
    var client: NewsCatcherClient!
    var cancellables: Set<AnyCancellable>!
    
    override func setUpWithError() throws {
        client = NewsCatcherClient(apiKey: "test_api_key")
        cancellables = Set<AnyCancellable>()
    }
    
    override func tearDownWithError() throws {
        cancellables = nil
        client = nil
    }
    
    func testBasicSearch() throws {
        let expectation = XCTestExpectation(description: "Search completes")
        
        let params = SearchParams(query: "iOS development")
        
        client.search(params: params)
            .sink(
                receiveCompletion: { completion in
                    if case .failure(let error) = completion {
                        XCTFail("Search failed: \(error)")
                    }
                    expectation.fulfill()
                },
                receiveValue: { response in
                    XCTAssertEqual(response.status, "ok")
                    XCTAssertGreaterThan(response.articles.count, 0)
                }
            )
            .store(in: &cancellables)
        
        wait(for: [expectation], timeout: 10.0)
    }
    
    func testSearchBuilder() throws {
        let expectation = XCTestExpectation(description: "Search builder completes")
        
        let builder = NewsSearchBuilder(client: client, query: "artificial intelligence")
        
        builder.fromSources(["techcrunch.com", "wired.com"])
               .inLanguages(["en"])
               .lastDays(7)
               .pageSize(20)
               .executePublisher()
            .sink(
                receiveCompletion: { completion in
                    expectation.fulfill()
                },
                receiveValue: { response in
                    XCTAssertGreaterThan(response.articles.count, 0)
                }
            )
            .store(in: &cancellables)
        
        wait(for: [expectation], timeout: 10.0)
    }
    
    func testOfflineCache() throws {
        // Test that cached articles are returned when offline
        // This would require mocking network conditions
        let cacheKey = "test_search_cache"
        let mockResponse = SearchResponse(/* mock data */)
        
        client.cache.set(key: cacheKey, value: mockResponse)
        
        // Simulate offline condition
        client.networkMonitor.simulateOffline()
        
        let cachedResult: SearchResponse? = client.cache.get(key: cacheKey)
        XCTAssertNotNil(cachedResult)
        XCTAssertEqual(cachedResult?.status, "ok")
    }
    
    func testRateLimiting() throws {
        let expectation = XCTestExpectation(description: "Rate limiting works")
        expectation.expectedFulfillmentCount = 6 // 6 requests
        
        let startTime = Date()
        
        // Make 6 requests rapidly (should be rate limited)
        for i in 0..<6 {
            let params = SearchParams(query: "test \(i)")
            client.search(params: params)
                .sink(
                    receiveCompletion: { _ in expectation.fulfill() },
                    receiveValue: { _ in }
                )
                .store(in: &cancellables)
        }
        
        wait(for: [expectation], timeout: 15.0)
        
        let elapsed = Date().timeIntervalSince(startTime)
        XCTAssertGreaterThan(elapsed, 1.0) // Should take more than 1 second due to rate limiting
    }
}
```

### Android Testing Framework
```kotlin
@RunWith(AndroidJUnit4::class)
class NewsCatcherClientTest {
    
    @get:Rule
    val instantExecutorRule = InstantTaskExecutorRule()
    
    private lateinit var client: NewsCatcherClient
    private lateinit var testScope: TestScope
    
    @Before
    fun setUp() {
        testScope = TestScope()
        client = NewsCatcherClient.create(
            apiKey = "test_api_key",
            config = ClientConfig(baseUrl = "https://test-api.newscatcher.com")
        )
    }
    
    @Test
    fun `test basic search functionality`() = testScope.runTest {
        val params = SearchParams(q = "Android development")
        
        val result = client.search(params)
        
        result.fold(
            onSuccess = { response ->
                assertEquals("ok", response.status)
                assertTrue(response.articles.isNotEmpty())
            },
            onFailure = { error ->
                fail("Search should not fail: $error")
            }
        )
    }
    
    @Test
    fun `test search flow reactive pattern`() = testScope.runTest {
        val params = SearchParams(q = "Kotlin programming")
        
        client.searchFlow(params)
            .test {
                val response = awaitItem()
                assertEquals("ok", response.status)
                assertTrue(response.articles.isNotEmpty())
                awaitComplete()
            }
    }
    
    @Test
    fun `test bulk search concurrent execution`() = testScope.runTest {
        val queries = listOf("AI", "blockchain", "quantum computing")
        
        val startTime = System.currentTimeMillis()
        val results = client.bulkSearch(queries)
        val endTime = System.currentTimeMillis()
        
        assertEquals(3, results.size)
        
        // Should complete faster than sequential requests due to concurrency
        val elapsed = endTime - startTime
        assertTrue("Bulk search should be faster than sequential", elapsed < 10000)
    }
    
    @Test
    fun `test pagination flow`() = testScope.runTest {
        val params = SearchParams(q = "test query")
        
        val articles = client.getAllResults(params, maxArticles = 50)
            .take(50)
            .toList()
        
        assertEquals(50, articles.size)
    }
    
    @Test
    fun `test error handling`() = testScope.runTest {
        // Test authentication error
        val unauthorizedClient = NewsCatcherClient.create(apiKey = "invalid_key")
        
        val result = unauthorizedClient.search(SearchParams(q = "test"))
        
        result.fold(
            onSuccess = { fail("Should have failed with invalid API key") },
            onFailure = { error ->
                assertTrue(error is AuthenticationException)
            }
        )
    }
    
    @Test
    fun `test offline caching`() = testScope.runTest {
        val mockArticles = listOf(
            Article(title = "Test Article 1", link = "https://example.com/1"),
            Article(title = "Test Article 2", link = "https://example.com/2")
        )
        
        // Save articles to cache
        val database = NewsDatabase.getDatabase(InstrumentationRegistry.getInstrumentation().targetContext)
        val cachedArticles = mockArticles.map { article ->
            CachedArticle(
                id = article.id ?: article.link,
                title = article.title,
                link = article.link,
                publishedDate = article.publishedDate?.time,
                author = article.author,
                cleanUrl = article.cleanUrl,
                excerpt = article.excerpt,
                summary = article.summary,
                country = article.country,
                language = article.language,
                searchQuery = "test query"
            )
        }
        
        database.articleDao().insertArticles(cachedArticles)
        
        // Retrieve cached articles
        val retrieved = database.articleDao().getArticlesForQuery("test query")
        
        assertEquals(2, retrieved.size)
        assertEquals("Test Article 1", retrieved.first().title)
    }
}
```

### Flutter Plugin Implementation
```dart
// Flutter plugin for cross-platform mobile development
import 'dart:async';
import 'dart:convert';
import 'package:flutter/services.dart';
import 'package:http/http.dart' as http;

class NewsCatcherPlugin {
  static const MethodChannel _channel = MethodChannel('newscatcher_flutter');
  static const EventChannel _streamChannel = EventChannel('newscatcher_stream');
  
  String? _apiKey;
  String _baseUrl = 'https://api.newscatcher.com/v2';
  
  /// Initialize the plugin with API key
  Future<void> initialize(String apiKey, {String? baseUrl}) async {
    _apiKey = apiKey;
    if (baseUrl != null) _baseUrl = baseUrl;
    
    await _channel.invokeMethod('initialize', {
      'apiKey': apiKey,
      'baseUrl': _baseUrl,
    });
  }
  
  /// Search for articles
  Future<SearchResponse> search(SearchParams params) async {
    _ensureInitialized();
    
    try {
      final result = await _channel.invokeMethod('search', params.toMap());
      return SearchResponse.fromMap(result);
    } on PlatformException catch (e) {
      throw _handlePlatformException(e);
    }
  }
  
  /// Get latest headlines
  Future<HeadlinesResponse> getLatestHeadlines([HeadlinesParams? params]) async {
    _ensureInitialized();
    
    try {
      final result = await _channel.invokeMethod('getLatestHeadlines', params?.toMap() ?? {});
      return HeadlinesResponse.fromMap(result);
    } on PlatformException catch (e) {
      throw _handlePlatformException(e);
    }
  }
  
  /// Stream articles in real-time
  Stream<Article> streamArticles(StreamParams params) {
    _ensureInitialized();
    
    return _streamChannel
        .receiveBroadcastStream(params.toMap())
        .map((dynamic event) {
          if (event['type'] == 'article') {
            return Article.fromMap(event['article']);
          } else if (event['type'] == 'error') {
            throw NewsCatcherException(event['message']);
          }
          throw Exception('Unknown stream event type');
        });
  }
  
  /// Enable background sync
  Future<void> enableBackgroundSync(bool enabled) async {
    await _channel.invokeMethod('enableBackgroundSync', {'enabled': enabled});
  }
  
  /// Get cached articles for offline viewing
  Future<List<Article>> getCachedArticles(String query) async {
    try {
      final result = await _channel.invokeMethod('getCachedArticles', {'query': query});
      final List<dynamic> articleMaps = result['articles'];
      return articleMaps.map((map) => Article.fromMap(map)).toList();
    } on PlatformException catch (e) {
      throw _handlePlatformException(e);
    }
  }
  
  void _ensureInitialized() {
    if (_apiKey == null) {
      throw Exception('NewsCatcher plugin not initialized. Call initialize() first.');
    }
  }
  
  NewsCatcherException _handlePlatformException(PlatformException e) {
    switch (e.code) {
      case 'AUTHENTICATION_ERROR':
        return AuthenticationException(e.message ?? 'Authentication failed');
      case 'RATE_LIMIT_ERROR':
        return RateLimitException(e.message ?? 'Rate limit exceeded');
      case 'VALIDATION_ERROR':
        return ValidationException(e.message ?? 'Invalid parameters');
      case 'NETWORK_ERROR':
        return NetworkException(e.message ?? 'Network error');
      default:
        return NewsCatcherException(e.message ?? 'Unknown error');
    }
  }
}

// Data models for Flutter
class Article {
  final String title;
  final String link;
  final DateTime? publishedDate;
  final String? author;
  final String? cleanUrl;
  final String? excerpt;
  final String? summary;
  final String? country;
  final String? language;
  final Sentiment? sentiment;
  final double? sentimentScore;
  final String? id;
  
  Article({
    required this.title,
    required this.link,
    this.publishedDate,
    this.author,
    this.cleanUrl,
    this.excerpt,
    this.summary,
    this.country,
    this.language,
    this.sentiment,
    this.sentimentScore,
    this.id,
  });
  
  factory Article.fromMap(Map<String, dynamic> map) {
    return Article(
      title: map['title'] ?? '',
      link: map['link'] ?? '',
      publishedDate: map['published_date'] != null 
          ? DateTime.tryParse(map['published_date']) 
          : null,
      author: map['author'],
      cleanUrl: map['clean_url'],
      excerpt: map['excerpt'],
      summary: map['summary'],
      country: map['country'],
      language: map['language'],
      sentiment: map['sentiment'] != null 
          ? Sentiment.values.firstWhere((e) => e.name == map['sentiment'])
          : null,
      sentimentScore: map['sentiment_score']?.toDouble(),
      id: map['_id'],
    );
  }
  
  Map<String, dynamic> toMap() {
    return {
      'title': title,
      'link': link,
      'published_date': publishedDate?.toIso8601String(),
      'author': author,
      'clean_url': cleanUrl,
      'excerpt': excerpt,
      'summary': summary,
      'country': country,
      'language': language,
      'sentiment': sentiment?.name,
      'sentiment_score': sentimentScore,
      '_id': id,
    };
  }
}

enum Sentiment { positive, negative, neutral }

// Flutter widget for news display
class NewsArticleCard extends StatelessWidget {
  final Article article;
  final VoidCallback? onTap;
  
  const NewsArticleCard({
    Key? key,
    required this.article,
    this.onTap,
  }) : super(key: key);
  
  @override
  Widget build(BuildContext context) {
    return Card(
      margin: EdgeInsets.symmetric(horizontal: 16, vertical: 8),
      child: InkWell(
        onTap: onTap,
        child: Padding(
          padding: EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                article.title,
                style: Theme.of(context).textTheme.headline6,
                maxLines: 2,
                overflow: TextOverflow.ellipsis,
              ),
              SizedBox(height: 8),
              if (article.excerpt != null) ...[
                Text(
                  article.excerpt!,
                  style: Theme.of(context).textTheme.bodyText2,
                  maxLines: 3,
                  overflow: TextOverflow.ellipsis,
                ),
                SizedBox(height: 8),
              ],
              Row(
                children: [
                  if (article.cleanUrl != null) ...[
                    Icon(Icons.language, size: 16, color: Colors.grey),
                    SizedBox(width: 4),
                    Text(
                      Uri.parse(article.cleanUrl!).host,
                      style: Theme.of(context).textTheme.caption,
                    ),
                  ],
                  Spacer(),
                  if (article.publishedDate != null) ...[
                    Icon(Icons.access_time, size: 16, color: Colors.grey),
                    SizedBox(width: 4),
                    Text(
                      _formatDate(article.publishedDate!),
                      style: Theme.of(context).textTheme.caption,
                    ),
                  ],
                  if (article.sentiment != null) ...[
                    SizedBox(width: 8),
                    _SentimentIndicator(sentiment: article.sentiment!),
                  ],
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }
  
  String _formatDate(DateTime date) {
    final now = DateTime.now();
    final difference = now.difference(date);
    
    if (difference.inDays > 0) {
      return '${difference.inDays}d ago';
    } else if (difference.inHours > 0) {
      return '${difference.inHours}h ago';
    } else {
      return '${difference.inMinutes}m ago';
    }
  }
}

class _SentimentIndicator extends StatelessWidget {
  final Sentiment sentiment;
  
  const _SentimentIndicator({required this.sentiment});
  
  @override
  Widget build(BuildContext context) {
    Color color;
    IconData icon;
    
    switch (sentiment) {
      case Sentiment.positive:
        color = Colors.green;
        icon = Icons.sentiment_satisfied;
        break;
      case Sentiment.negative:
        color = Colors.red;
        icon = Icons.sentiment_dissatisfied;
        break;
      case Sentiment.neutral:
        color = Colors.grey;
        icon = Icons.sentiment_neutral;
        break;
    }
    
    return Icon(icon, size: 16, color: color);
  }
}
```

## Push Notifications Integration

### iOS Push Notifications
```swift
import UserNotifications

@available(iOS 13.0, *)
class NewsNotificationManager: NSObject, ObservableObject {
    
    @Published var notificationPermissionStatus: UNAuthorizationStatus = .notDetermined
    
    override init() {
        super.init()
        checkNotificationPermission()
    }
    
    func requestNotificationPermission() {
        UNUserNotificationCenter.current().requestAuthorization(options: [.alert, .badge, .sound]) { granted, error in
            DispatchQueue.main.async {
                if granted {
                    self.notificationPermissionStatus = .authorized
                } else {
                    self.notificationPermissionStatus = .denied
                }
            }
        }
    }
    
    private func checkNotificationPermission() {
        UNUserNotificationCenter.current().getNotificationSettings { settings in
            DispatchQueue.main.async {
                self.notificationPermissionStatus = settings.authorizationStatus
            }
        }
    }
    
    func scheduleBreakingNewsNotification(article: Article) {
        guard notificationPermissionStatus == .authorized else { return }
        
        let content = UNMutableNotificationContent()
        content.title = "Breaking News"
        content.body = article.title
        content.sound = .default
        content.badge = 1
        
        // Add rich content if available
        if let excerpt = article.excerpt {
            content.subtitle = excerpt
        }
        
        // Custom actions
        let readAction = UNNotificationAction(
            identifier: "READ_ACTION",
            title: "Read Now",
            options: [.foreground]
        )
        
        let saveAction = UNNotificationAction(
            identifier: "SAVE_ACTION",
            title: "Save for Later",
            options: []
        )
        
        let category = UNNotificationCategory(
            identifier: "BREAKING_NEWS",
            actions: [readAction, saveAction],
            intentIdentifiers: [],
            options: []
        )
        
        UNUserNotificationCenter.current().setNotificationCategories([category])
        content.categoryIdentifier = "BREAKING_NEWS"
        
        // Store article data for later retrieval
        content.userInfo = [
            "article_url": article.link,
            "article_id": article.id ?? "",
            "notification_type": "breaking_news"
        ]
        
        // Immediate delivery for breaking news
        let trigger = UNTimeIntervalNotificationTrigger(timeInterval: 1, repeats: false)
        let request = UNNotificationRequest(
            identifier: "breaking_news_\(article.id ?? UUID().uuidString)",
            content: content,
            trigger: trigger
        )
        
        UNUserNotificationCenter.current().add(request) { error in
            if let error = error {
                print("Failed to schedule notification: \(error)")
            }
        }
    }
}
```

### Android Push Notifications
```kotlin
class NewsNotificationManager(private val context: Context) {
    
    companion object {
        const val CHANNEL_BREAKING_NEWS = "breaking_news"
        const val CHANNEL_DAILY_DIGEST = "daily_digest"
        const val CHANNEL_TOPIC_ALERTS = "topic_alerts"
    }
    
    private val notificationManager = NotificationManagerCompat.from(context)
    
    init {
        createNotificationChannels()
    }
    
    private fun createNotificationChannels() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val channels = listOf(
                NotificationChannel(
                    CHANNEL_BREAKING_NEWS,
                    "Breaking News",
                    NotificationManager.IMPORTANCE_HIGH
                ).apply {
                    description = "Critical breaking news alerts"
                    enableVibration(true)
                    setSound(
                        RingtoneManager.getDefaultUri(RingtoneManager.TYPE_NOTIFICATION),
                        AudioAttributes.Builder()
                            .setUsage(AudioAttributes.USAGE_NOTIFICATION)
                            .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
                            .build()
                    )
                },
                
                NotificationChannel(
                    CHANNEL_DAILY_DIGEST,
                    "Daily News Digest",
                    NotificationManager.IMPORTANCE_DEFAULT
                ).apply {
                    description = "Daily summary of news in your topics"
                },
                
                NotificationChannel(
                    CHANNEL_TOPIC_ALERTS,
                    "Topic Alerts",
                    NotificationManager.IMPORTANCE_DEFAULT
                ).apply {
                    description = "Alerts for your followed topics"
                }
            )
            
            val manager = context.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
            channels.forEach { manager.createNotificationChannel(it) }
        }
    }
    
    fun sendBreakingNewsNotification(article: Article) {
        val intent = Intent(context, MainActivity::class.java).apply {
            putExtra("article_url", article.link)
            putExtra("notification_type", "breaking_news")
            flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TASK
        }
        
        val pendingIntent = PendingIntent.getActivity(
            context, 
            System.currentTimeMillis().toInt(),
            intent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )
        
        val notification = NotificationCompat.Builder(context, CHANNEL_BREAKING_NEWS)
            .setSmallIcon(R.drawable.ic_news_notification)
            .setContentTitle("🚨 Breaking News")
            .setContentText(article.title)
            .setStyle(
                NotificationCompat.BigTextStyle()
                    .bigText(article.excerpt ?: article.title)
                    .setSummaryText(article.cleanUrl?.let { Uri.parse(it).host })
            )
            .setPriority(NotificationCompat.PRIORITY_HIGH)
            .setDefaults(NotificationCompat.DEFAULT_ALL)
            .setContentIntent(pendingIntent)
            .setAutoCancel(true)
            .addAction(
                R.drawable.ic_read,
                "Read Now",
                createReadNowPendingIntent(article)
            )
            .addAction(
                R.drawable.ic_save,
                "Save",
                createSaveArticlePendingIntent(article)
            )
            .build()
        
        notificationManager.notify(
            "breaking_news_${article.id}".hashCode(),
            notification
        )
    }
    
    fun sendDailyDigest(articles: List<Article>, topicName: String) {
        val digestText = buildString {
            appendLine("Top stories in $topicName:")
            articles.take(5).forEachIndexed { index, article ->
                appendLine("${index + 1}. ${article.title}")
            }
        }
        
        val intent = Intent(context, MainActivity::class.java).apply {
            putExtra("notification_type", "daily_digest")
            putExtra("topic", topicName)
        }
        
        val pendingIntent = PendingIntent.getActivity(
            context,
            topicName.hashCode(),
            intent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )
        
        val notification = NotificationCompat.Builder(context, CHANNEL_DAILY_DIGEST)
            .setSmallIcon(R.drawable.ic_news_digest)
            .setContentTitle("Daily News: $topicName")
            .setContentText("${articles.size} new articles")
            .setStyle(
                NotificationCompat.BigTextStyle()
                    .bigText(digestText)
            )
            .setContentIntent(pendingIntent)
            .setAutoCancel(true)
            .build()
        
        notificationManager.notify(
            "daily_digest_$topicName".hashCode(),
            notification
        )
    }
}
```

## Performance Optimization for Mobile

### Memory Management
```swift
// iOS memory management
class MobileOptimizedCache {
    private var cache: NSCache<NSString, AnyObject>
    private let memoryWarningObserver: NSObjectProtocol
    
    init() {
        cache = NSCache<NSString, AnyObject>()
        cache.totalCostLimit = 50 * 1024 * 1024 // 50MB limit
        cache.countLimit = 1000 // Max 1000 objects
        
        // Handle memory warnings
        memoryWarningObserver = NotificationCenter.default.addObserver(
            forName: UIApplication.didReceiveMemoryWarningNotification,
            object: nil,
            queue: .main
        ) { [weak self] _ in
            self?.cache.removeAllObjects()
        }
    }
    
    deinit {
        NotificationCenter.default.removeObserver(memoryWarningObserver)
    }
}
```

```kotlin
// Android memory optimization
class MobileOptimizedCache(private val context: Context) {
    
    private val cache = LruCache<String, Any>(calculateCacheSize())
    private val componentCallbacks = object : ComponentCallbacks2 {
        override fun onConfigurationChanged(newConfig: Configuration) {}
        
        override fun onLowMemory() {
            cache.evictAll()
        }
        
        override fun onTrimMemory(level: Int) {
            when (level) {
                ComponentCallbacks2.TRIM_MEMORY_UI_HIDDEN,
                ComponentCallbacks2.TRIM_MEMORY_BACKGROUND -> {
                    cache.trimToSize(cache.size() / 2)
                }
                ComponentCallbacks2.TRIM_MEMORY_MODERATE,
                ComponentCallbacks2.TRIM_MEMORY_COMPLETE -> {
                    cache.evictAll()
                }
            }
        }
    }
    
    init {
        context.registerComponentCallbacks(componentCallbacks)
    }
    
    private fun calculateCacheSize(): Int {
        val activityManager = context.getSystemService(Context.ACTIVITY_SERVICE) as ActivityManager
        val memoryInfo = ActivityManager.MemoryInfo()
        activityManager.getMemoryInfo(memoryInfo)
        
        // Use 1/8 of available memory for cache
        return (memoryInfo.availMem / 8).toInt()
    }
}
```

This comprehensive mobile SDK implementation provides native performance, offline capabilities, and seamless integration with platform-specific features for both iOS and Android applications.