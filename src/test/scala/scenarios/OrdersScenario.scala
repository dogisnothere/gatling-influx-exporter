package scenarios

import io.gatling.core.Predef.scenario
import io.gatling.core.structure.ScenarioBuilder
import requests.OrdersRequests._

object OrdersScenario {
  def CheckOrdersScenario(): ScenarioBuilder = scenario("Check orders scenario")
    .exec(getOrdersListRequest)
    .exec(getOrderStatusIdRequest)
}
